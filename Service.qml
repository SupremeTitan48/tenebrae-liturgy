// The liturgical day and the day's Mass readings, shared by the pill, the
// panel and the marks (tenebrae.json "widget.service").
//
// The day is computed offline (lib/LiturgicalCalendar.js) whenever the date
// or a setting changes; the shared Sdk.now clock wakes it once a minute and
// nothing else runs on a timer while the readings are in hand.
//
// Readings come from the USCCB daily readings RSS feed when the "readings"
// setting is on (off by default: the feed carries copyrighted Bible texts,
// see docs/liturgy.md). The feed is fetched at most once per day when today's
// readings are not cached, and again only after a failure, with growing
// delays (5 min, 15 min, 1 h, then hourly). The parsed feed is cached in the
// extension's cache folder (readings.json), so a restart or an offline day
// shows what was fetched. Nothing about the user is sent: a plain GET of a
// public feed.
import QtQuick
import qs.sdk
import "lib/LiturgicalCalendar.js" as LiturgicalCalendar
import "lib/ReadingsFeed.js" as Feed
import "lib/Colours.js" as Colours

SdkService {
    id: root

    readonly property string feedUrl: "https://bible.usccb.org/readings.rss"

    // --- settings (tenebrae.json "widget.settings") -----------------------------
    readonly property var settings: root.extension?.settings ?? ({})
    readonly property bool readingsEnabled: root.settings.readings === true
    readonly property string calendarName: root.settings.calendar ?? "united-states"
    readonly property string textStyle: root.settings.text ?? "day"
    readonly property bool showMemorials: root.settings.showMemorials ?? true
    readonly property bool showOrdinaryDays: root.settings.showOrdinaryDays ?? true
    // "calendar" (the calendar's own practice), "sunday" or "day".
    function transfer(value: var): var {
        return value === "sunday" ? true : value === "day" ? false : undefined;
    }
    readonly property var options: ({
        calendar: root.calendarName,
        epiphanyOnSunday: root.transfer(root.settings.epiphany),
        ascensionOnSunday: root.transfer(root.settings.ascension),
        corpusChristiOnSunday: root.transfer(root.settings.corpusChristi)
    })

    // --- the day ----------------------------------------------------------------
    readonly property date now: Sdk.now
    readonly property string dateKey: Sdk.dayKey
    readonly property var day: root.describeDate(root.now)
    function describeDate(d: date): var {
        return LiturgicalCalendar.describe(new Date(d.getFullYear(), d.getMonth(), d.getDate()), root.options);
    }
    // A holy day of obligation in the United States besides Sundays:
    // Mary, Mother of God (1 January), the Ascension when kept on its
    // Thursday, the Assumption (15 August), All Saints (1 November), the
    // Immaculate Conception (8 December) and Christmas. 1 January,
    // 15 August and 1 November are not of obligation on a Saturday or a
    // Monday (USCCB, 1991). Other calendars: those six days only.
    function isObligation(day: var, d: date): bool {
        if (!day || day.celebration.rank !== "solemnity")
            return false;
        const m = d.getMonth() + 1, dd = d.getDate(), wd = d.getDay();
        const key = m + "-" + dd;
        if (key === "12-25" || key === "12-8")
            return true;
        if (key === "1-1" || key === "8-15" || key === "11-1")
            return root.calendarName !== "united-states" || (wd !== 6 && wd !== 1);
        return wd === 4 && /Ascension/.test(day.celebration.name);
    }
    function textFor(day: var): string {
        return day ? LiturgicalCalendar.pillText(day, root.textStyle, root.showMemorials) : "";
    }
    readonly property string pillText: root.textFor(root.day)
    // The place in the season, also shown under a named day in the panel.
    readonly property string seasonPhrase: root.day ? LiturgicalCalendar.seasonPhrase(root.day, root.textStyle) : ""
    readonly property string rankLabel: root.rankLabelFor(root.day)
    function rankLabelFor(day: var): string {
        return day ? LiturgicalCalendar.rankLabel(day.celebration.rank) : "";
    }
    readonly property string colorLabel: root.day ? LiturgicalCalendar.colorLabel(root.day.color) : ""
    readonly property date nextSunday: {
        const date = new Date(root.now);
        date.setDate(date.getDate() + (7 - date.getDay()));
        return date;
    }
    readonly property var sunday: LiturgicalCalendar.describe(root.nextSunday, root.options)
    // The pill is out on named days, and on every day with showOrdinaryDays.
    readonly property bool wanted: root.day !== null && (root.day.named || root.showOrdinaryDays)

    // Colours and signs (lib/Colours.js).
    readonly property color mutedColor: Sdk.theme.colors.surfaceContentMuted
    readonly property color swatchColor: root.day ? Colours.swatch(root.day.color, root.mutedColor) : root.mutedColor
    function seasonGlyph(season: string, colourName: string): var {
        return Colours.seasonGlyph(season, colourName, Sdk.lightMode, root.mutedColor);
    }

    // --- readings ---------------------------------------------------------------
    // "off" | "loading" | "ready" | "pending" (the feed has no item for today
    // yet) | "error"
    property string readingsState: root.readingsEnabled ? "loading" : "off"
    property string readingsError: ""
    // Today's item: { date, title, link, sections: [{ label, citation, text }], notice }
    readonly property var readings: {
        const items = root.feedItems;
        for (let i = 0; i < items.length; i++) {
            if (items[i].date === root.dateKey)
                return items[i];
        }
        return null;
    }
    property var feedItems: []
    property bool cacheRead: false
    property string lastAttemptDay: ""
    property int failures: 0
    property bool fetching: false
    readonly property var retryMinutes: [5, 15, 60]

    function ingest(xml: string): bool {
        const items = Feed.parse(xml);
        if (items.length === 0)
            return false;
        root.feedItems = items;
        root.extension?.writeCache("readings.json",
            JSON.stringify({ version: 1, fetched: new Date().toISOString(), items: items }) + "\n");
        return true;
    }

    function readCacheText(text: var): void {
        try {
            const data = text ? JSON.parse(text) : null;
            if (data && Array.isArray(data.items))
                root.feedItems = data.items.filter(i => i && typeof i.date === "string" && Array.isArray(i.sections));
        } catch (e) {}
        root.cacheRead = true;
        root.updateState();
    }

    function updateState(): void {
        if (!root.readingsEnabled) {
            root.readingsState = "off";
            return;
        }
        if (root.readings) {
            root.readingsState = "ready";
            retry.stop();
            return;
        }
        if (root.fetching)
            return;
        if (root.lastAttemptDay === root.dateKey && root.failures === 0) {
            // Fetched today and the feed had nothing for today yet.
            root.readingsState = "pending";
            return;
        }
        root.fetch();
    }

    function fetch(): void {
        if (!root.readingsEnabled || !root.cacheRead || root.fetching || !root.extension)
            return;
        root.readingsState = "loading";
        root.lastAttemptDay = root.dateKey;
        root.fetching = true;
        root.extension.fetch(root.feedUrl, { timeoutMs: 20000 }, result => {
            root.fetching = false;
            if (result.ok && root.ingest(result.text)) {
                root.failures = 0;
                root.readingsError = "";
                if (!root.readings) {
                    root.readingsState = "pending";
                    // The feed tends to add the day early in the morning.
                    retry.interval = 60 * 60000;
                    retry.restart();
                }
                root.updateState();
                return;
            }
            root.failed(result.status ? "The readings feed answered " + result.status + "."
                : result.error === "no answer in time" ? "The readings feed did not answer."
                : "Could not reach the readings feed.");
        });
    }

    function failed(message: string): void {
        root.readingsError = message;
        root.readingsState = root.readings ? "ready" : "error";
        root.failures++;
        retry.interval = root.retryMinutes[Math.min(root.failures - 1, root.retryMinutes.length - 1)] * 60000;
        retry.restart();
    }

    // Opening the panel tries again at once after a failure.
    function refresh(): void {
        if (root.readingsState === "error" || root.readingsState === "pending")
            root.fetch();
    }

    onDateKeyChanged: root.updateState()
    onReadingsEnabledChanged: root.updateState()
    Component.onCompleted: {
        if (root.extension)
            root.extension.readCache("readings.json", text => root.readCacheText(text));
        else
            root.readCacheText(null);
    }

    Timer {
        id: retry
        onTriggered: root.fetch()
    }
}
