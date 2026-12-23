// What the liturgy adds to Tenebrae's calendar and lock screen
// (tenebrae.json "widget.marks"):
//   a dot under Sundays, solemnities and feasts in the calendar's month, in
//   the warning colour on a holy day of obligation besides Sundays;
//   the day's celebration under the selected day's title (it opens the panel);
//   the day's celebration and its season's sign under the lock screen's date.
import QtQuick
import qs.sdk

SdkMarks {
    id: root

    readonly property var service: root.extension?.service ?? null

    function mark(d: date): var {
        const day = root.service?.describeDate(d) ?? null;
        if (!day)
            return null;
        const rank = day.celebration.rank;
        if (rank !== "solemnity" && rank !== "feast" && rank !== "sunday" && d.getDay() !== 0)
            return null;
        return { dot: root.service.isObligation(day, d) ? "warning" : "accent", label: day.celebration.name };
    }

    function headline(d: date): string {
        const day = root.service?.describeDate(d) ?? null;
        return day && day.named ? day.celebration.name : "";
    }

    // The same rule as the pill: days without a name only with "Ordinary days" on.
    function lockLine(d: date): var {
        const s = root.service;
        const day = s?.describeDate(d) ?? null;
        if (!day || (!day.named && !s.showOrdinaryDays))
            return null;
        const text = s.textFor(day);
        const rank = day.named ? s.rankLabelFor(day) : "";
        return {
            text: rank !== "" && text !== rank ? text + " · " + rank : text,
            glyph: s.seasonGlyph(day.seasonIcon, day.seasonColor)
        };
    }
}
