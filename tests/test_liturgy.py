"""Tests for the Liturgy widget: the liturgical calendar computation, the
USCCB readings feed parser, the service, the pill, the panel and the marks.

They run on Tenebrae's QML test harness (Quickshell stand-ins, PySide6), so
they need a Tenebrae checkout: this folder's own when the widget is bundled
in Tenebrae (extensions/liturgy), else the one TENEBRAE_SOURCE names.

    QT_QPA_PLATFORM=offscreen python tests/test_liturgy.py
    TENEBRAE_SOURCE=~/src/Tenebrae QT_QPA_PLATFORM=offscreen python tests/test_liturgy.py

The calendar is checked against published dates (Easter tables, the USCCB
liturgical calendar's transfers and the General Norms). The feed parser runs
on a synthetic sample in the feed's shape (tests/readings-sample.rss); it was
not run against the live feed here. Real network access, the real Quickshell
runtime and rendering are not covered; see docs/liturgy.md.
"""

from __future__ import annotations

import json
import os
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
TENEBRAE = Path(os.environ.get("TENEBRAE_SOURCE") or HERE.parents[1]).expanduser().resolve()
if not (TENEBRAE / "tests" / "qml" / "test_shell.py").is_file():
    sys.exit(f"Tenebrae's test harness is not in {TENEBRAE}; set TENEBRAE_SOURCE to a Tenebrae checkout")
sys.path.insert(0, str(TENEBRAE / "tests" / "qml"))
import test_shell as base  # noqa: E402  (sets up Qt, stand-ins and the import tree)
from test_shell import ShellTestCase, qs  # noqa: E402

import test_shell_m2 as m2  # noqa: E402
from extension_fixture import load_extensions  # noqa: E402

SAMPLE = (HERE / "tests" / "readings-sample.rss").read_text(encoding="utf-8")
LIB = (HERE / "lib").as_uri()


class LibCase(ShellTestCase):
    """QML snippets import the widget's own scripts as "LIB/<file>.js"."""

    def create(self, source: str, props: dict | None = None):
        return super().create(source.replace('"LIB/', '"' + LIB + "/"), props)


class CalendarTests(LibCase):
    def setUp(self):
        super().setUp()
        self.lib = self.create("""import QtQuick
import "LIB/LiturgicalCalendar.js" as L
QtObject {
 function day(y, m, d, opts) { return L.describe(new Date(y, m - 1, d), opts || {}); }
 function pill(y, m, d, opts, style, memorials) { return L.pillText(L.describe(new Date(y, m - 1, d), opts || {}), style || "day", memorials !== false); }
 function phrase(y, m, d, style) { return L.seasonPhrase(L.describe(new Date(y, m - 1, d), {}), style); }
 function easter(y) { const n = L.easter(y); const t = new Date(n * 86400000); return t.toISOString().slice(0, 10); }
}""")

    def call(self, fn, *args):
        return m2.M2Case.js(self, self.lib, fn, *args)

    def day(self, y, m, d, **opts):
        return self.call("day", y, m, d, opts)

    def name(self, y, m, d, **opts):
        return self.day(y, m, d, **opts)["celebration"]["name"]

    def test_easter_dates(self):
        known = {1961: "1961-04-02", 2000: "2000-04-23", 2008: "2008-03-23", 2011: "2011-04-24", 2019: "2019-04-21",
                 2024: "2024-03-31", 2025: "2025-04-20", 2026: "2026-04-05", 2027: "2027-03-28", 2038: "2038-04-25",
                 2285: "2285-03-22"}
        for year, date in known.items():
            self.assertEqual(self.call("easter", year), date, year)

    def test_seasons_and_day_counts(self):
        cases = [
            ((2026, 11, 17), "ordinary", 33, "226th day of Ordinary Time"),
            ((2026, 11, 29), "advent", 1, "1st day of Advent"),
            ((2026, 12, 24), "advent", 4, "26th day of Advent"),
            ((2026, 12, 25), "christmas", 0, "1st day of Christmas"),
            ((2027, 1, 10), "christmas", 0, "17th day of Christmas"),
            ((2027, 1, 11), "ordinary", 1, "1st day of Ordinary Time"),
            ((2027, 2, 10), "lent", 0, "1st day of Lent"),
            ((2027, 3, 24), "lent", 6, "43rd day of Lent"),
            ((2027, 3, 26), "triduum", 0, "2nd day of the Triduum"),
            ((2027, 3, 28), "easter", 1, "1st day of Easter"),
            ((2027, 5, 16), "easter", 8, "50th day of Easter"),
            ((2027, 5, 18), "ordinary", 7, "44th day of Ordinary Time"),
        ]
        for (y, m, d), season, week, phrase in cases:
            day = self.day(y, m, d)
            self.assertEqual(day["season"], season, (y, m, d))
            self.assertEqual(day["week"], week, (y, m, d))
            self.assertEqual(self.call("phrase", y, m, d, "day"), phrase, (y, m, d))
        self.assertEqual(self.call("phrase", 2026, 11, 17, "week"), "Tuesday, 33rd week of Ordinary Time")

    def test_proper_of_time(self):
        self.assertEqual(self.name(2026, 11, 22), "Our Lord Jesus Christ, King of the Universe")
        self.assertEqual(self.name(2026, 11, 29), "First Sunday of Advent")
        self.assertEqual(self.name(2026, 12, 13), "Third Sunday of Advent")
        self.assertEqual(self.day(2026, 12, 13)["color"], "rose")
        self.assertEqual(self.name(2026, 12, 18), "Friday, December 18")
        self.assertEqual(self.name(2026, 12, 27), "The Holy Family of Jesus, Mary and Joseph")
        # Christmas on a Sunday: the Holy Family on December 30.
        self.assertEqual(self.name(2022, 12, 30), "The Holy Family of Jesus, Mary and Joseph")
        self.assertEqual(self.name(2027, 2, 10), "Ash Wednesday")
        self.assertEqual(self.name(2027, 3, 7), "Fourth Sunday of Lent")
        self.assertEqual(self.day(2027, 3, 7)["color"], "rose")
        self.assertEqual(self.name(2027, 3, 21), "Palm Sunday of the Passion of the Lord")
        self.assertEqual(self.name(2027, 3, 22), "Monday of Holy Week")
        self.assertEqual(self.day(2027, 3, 26)["color"], "red")
        self.assertEqual(self.name(2027, 3, 30), "Tuesday within the Octave of Easter")
        self.assertEqual(self.name(2027, 4, 4), "Second Sunday of Easter (Sunday of Divine Mercy)")
        self.assertEqual(self.name(2027, 5, 16), "Pentecost Sunday")
        self.assertEqual(self.day(2027, 5, 16)["color"], "red")
        self.assertEqual(self.name(2027, 5, 23), "The Most Holy Trinity")
        self.assertEqual(self.name(2027, 6, 4), "The Most Sacred Heart of Jesus")
        self.assertEqual(self.name(2026, 11, 15), "Thirty-third Sunday in Ordinary Time")
        self.assertEqual(self.name(2026, 11, 18), "Wednesday of the Thirty-third Week in Ordinary Time")

    def test_sunday_transfers_follow_the_calendar(self):
        # United States (default): Epiphany, Ascension, Corpus Christi on Sunday.
        self.assertEqual(self.name(2027, 1, 3), "The Epiphany of the Lord")
        self.assertEqual(self.name(2027, 5, 9), "The Ascension of the Lord")
        self.assertEqual(self.name(2027, 5, 30), "The Most Holy Body and Blood of Christ (Corpus Christi)")
        # Epiphany on Sunday January 7 or 8: the Baptism on the Monday after.
        self.assertEqual(self.name(2024, 1, 8), "The Baptism of the Lord")
        # General Roman Calendar: their own days.
        self.assertEqual(self.name(2027, 1, 6, calendar="general"), "The Epiphany of the Lord")
        self.assertEqual(self.name(2027, 5, 6, calendar="general"), "The Ascension of the Lord")
        self.assertEqual(self.name(2027, 5, 27, calendar="general"), "The Most Holy Body and Blood of Christ (Corpus Christi)")
        # A province that keeps the Ascension on Thursday.
        self.assertEqual(self.name(2027, 5, 6, ascensionOnSunday=False), "The Ascension of the Lord")
        self.assertNotEqual(self.name(2027, 5, 9, ascensionOnSunday=False), "The Ascension of the Lord")

    def test_saints_and_precedence(self):
        self.assertEqual(self.name(2026, 11, 17), "Saint Elizabeth of Hungary, Religious")
        self.assertEqual(self.day(2026, 11, 17)["celebration"]["rank"], "memorial")
        self.assertEqual(self.name(2026, 12, 12), "Our Lady of Guadalupe, Patroness of the Americas")
        self.assertEqual(self.name(2026, 12, 12, calendar="general"), "Saturday of the Second Week of Advent")
        self.assertEqual(self.name(2026, 11, 13), "Saint Frances Xavier Cabrini, Virgin")
        # A feast of a saint on a Sunday of Ordinary Time gives way to the Sunday...
        self.assertEqual(self.name(2026, 9, 21), "Saint Matthew, Apostle and Evangelist")
        self.assertEqual(self.name(2025, 9, 21), "Twenty-fifth Sunday in Ordinary Time")
        # ...a feast of the Lord does not.
        self.assertEqual(self.name(2025, 9, 14), "The Exaltation of the Holy Cross")
        # A solemnity outranks an Ordinary Time Sunday.
        self.assertEqual(self.name(2026, 11, 1), "All Saints")
        # Optional memorials are listed, not celebrated.
        day = self.day(2026, 6, 27)
        self.assertEqual(day["celebration"]["rank"], "weekday")
        self.assertEqual([o["rank"] for o in day["optional"]], ["optional"])
        # Memorials on Lent weekdays become commemorations; on Sundays they are omitted.
        lent = self.day(2026, 3, 7)  # Saturday of the Second Week of Lent
        self.assertEqual(lent["celebration"]["name"], "Saturday of the Second Week of Lent")
        self.assertEqual([o["rank"] for o in lent["optional"]], ["commemoration"])
        self.assertEqual(self.day(2027, 3, 7)["optional"], [])

    def test_impeded_solemnities_move(self):
        # Joseph on a Sunday of Lent: Monday. In Holy Week: the Saturday before Palm Sunday.
        self.assertEqual(self.name(2028, 3, 20), "Saint Joseph, Spouse of the Blessed Virgin Mary")
        self.assertEqual(self.name(2035, 3, 17), "Saint Joseph, Spouse of the Blessed Virgin Mary")
        # Annunciation in Holy Week: the Monday after Divine Mercy Sunday.
        self.assertEqual(self.name(2024, 4, 8), "The Annunciation of the Lord")
        # Immaculate Conception on an Advent Sunday: Monday.
        self.assertEqual(self.name(2024, 12, 9), "The Immaculate Conception of the Blessed Virgin Mary, Patroness of the USA")
        self.assertEqual(self.name(2024, 12, 8), "Second Sunday of Advent")
        self.assertEqual(self.name(2024, 12, 9, calendar="general"), "The Immaculate Conception of the Blessed Virgin Mary")

    def test_cycles(self):
        self.assertEqual((self.day(2026, 11, 17)["sundayCycle"], self.day(2026, 11, 17)["weekdayCycle"]), ("A", "II"))
        self.assertEqual((self.day(2026, 11, 29)["sundayCycle"], self.day(2026, 11, 29)["weekdayCycle"]), ("B", "I"))
        self.assertEqual(self.day(2024, 12, 1)["sundayCycle"], "C")
        self.assertEqual(self.day(2026, 11, 17)["readingsUrl"], "https://bible.usccb.org/bible/readings/111726.cfm")

    def test_pill_text(self):
        self.assertEqual(self.call("pill", 2026, 11, 17, {}, "day", True), "Saint Elizabeth of Hungary, Religious")
        self.assertEqual(self.call("pill", 2026, 11, 17, {}, "day", False), "226th day of Ordinary Time")
        self.assertEqual(self.call("pill", 2026, 11, 18, {}, "week", True), "Wednesday, 33rd week of Ordinary Time")
        self.assertEqual(self.call("pill", 2026, 11, 22, {}, "day", True), "Our Lord Jesus Christ, King of the Universe")
        self.assertEqual(self.call("pill", 2027, 5, 23, {}, "day", True), "Most Holy Trinity")
        self.assertEqual(self.call("pill", 2026, 12, 18, {}, "day", True), "20th day of Advent")
        self.assertEqual(self.call("pill", 2027, 3, 22, {}, "day", True), "Monday of Holy Week")

    def test_season_colour_and_icon(self):
        # (date, icon, season colour, the day's own colour)
        cases = [
            ((2026, 12, 2), "advent", "purple", "purple"),
            ((2026, 12, 13), "advent", "rose", "rose"),  # Gaudete Sunday
            ((2026, 12, 25), "christmas", "white", "white"),
            ((2026, 12, 26), "christmas", "white", "red"),  # Saint Stephen: the season stays white
            ((2026, 11, 17), "ordinary", "green", "white"),  # Saint Elizabeth: the season stays green
            ((2027, 2, 10), "lent", "purple", "purple"),  # Ash Wednesday
            ((2027, 3, 7), "lent", "rose", "rose"),  # Laetare Sunday
            ((2027, 3, 21), "lent", "red", "red"),  # Palm Sunday
            ((2027, 3, 25), "triduum", "white", "white"),  # Holy Thursday
            ((2027, 3, 26), "triduum", "red", "red"),  # Good Friday
            ((2027, 3, 28), "easter", "white", "white"),
            ((2027, 5, 16), "pentecost", "red", "red"),
            ((2027, 5, 23), "ordinary", "green", "white"),  # Trinity Sunday
        ]
        for (y, m, d), icon, season_color, day_color in cases:
            day = self.day(y, m, d)
            self.assertEqual((day["seasonIcon"], day["seasonColor"], day["color"]),
                             (icon, season_color, day_color), (y, m, d))

    def test_every_day_of_a_century_has_one_celebration(self):
        self.create("""import QtQuick
import "LIB/LiturgicalCalendar.js" as L
QtObject {
 objectName: "sweep"
 property string problems: {
  const bad = [];
  for (let y = 2000; y < 2100; y++) {
   for (let n = Date.UTC(y, 0, 1) / 86400000; n < Date.UTC(y + 1, 0, 1) / 86400000; n++) {
    const t = new Date(n * 86400000);
    const d = L.describe(new Date(t.getUTCFullYear(), t.getUTCMonth(), t.getUTCDate()), {});
    if (!d.celebration || !d.celebration.name || !d.season || d.seasonDay < 0 || !d.color || !d.seasonColor || !d.seasonIcon)
     bad.push(t.toISOString().slice(0, 10));
   }
  }
  return bad.slice(0, 5).join(",");
 }
}""")
        sweep = self.keep[-1]
        self.assertEqual(sweep.property("problems"), "")


class FeedTests(LibCase):
    def test_parses_the_feed_shape(self):
        obj = self.create("""import QtQuick
import "LIB/ReadingsFeed.js" as F
QtObject { property string xml; readonly property var items: F.parse(xml) }""", {"xml": SAMPLE})
        items = obj.property("items").toVariant() if hasattr(obj.property("items"), "toVariant") else obj.property("items")
        self.assertEqual([i["date"] for i in items], ["2026-11-11", "2026-11-10"])
        first = items[0]
        self.assertEqual(first["title"], "Memorial of Saint Martin of Tours, Bishop")
        self.assertEqual([s["label"] for s in first["sections"]], ["Reading 1", "Responsorial Psalm", "Alleluia", "Gospel"])
        self.assertEqual(first["sections"][1]["citation"], "Psalm 37:3-4, 18 and 23, 27 and 29")
        self.assertEqual(first["sections"][0]["text"],
                         "First line of the first reading,\nsecond line & more.\n\nA second paragraph “quoted”.")
        self.assertEqual(first["sections"][3]["text"], "The Gospel text, with markup removed.")
        self.assertNotIn("Other Mass", first["sections"][3]["text"])
        self.assertIn("copyright notice", first["notice"])
        self.assertEqual(items[1]["sections"][0]["citation"], "Titus 2:1-8")

    def test_garbage_gives_nothing(self):
        obj = self.create("""import QtQuick
import "LIB/ReadingsFeed.js" as F
QtObject { readonly property int n: F.parse("<html>not a feed</html>").length + F.parse(null).length }""")
        self.assertEqual(obj.property("n"), 0)


class ServiceAndPillTests(m2.M2Case):
    def load(self, settings: dict | None = None, enabled: list[str] | None = None):
        widgets = {"widgets": {"liturgy": settings}} if settings else {}
        return load_extensions(self, [HERE], widgets, enabled)

    def service(self, settings: dict | None = None):
        host = self.load(settings)
        self.assertEqual(host.property("cornerId"), "liturgy")
        return host.property("corner").property("service")

    def cache_view(self):
        return next(v for v in reversed(qs.FileView.instances)
                    if v.property("path").endswith("/extensions/liturgy/readings.json"))

    def test_manifest_is_valid_and_lint_clean(self):
        sys.path.insert(0, str(TENEBRAE / "services" / "configuration"))
        from tenebrae_config import extensions as X
        data, why = X.read_manifest(HERE)
        self.assertEqual(why, "")
        widget, why = X.check_widget(HERE, data)
        self.assertEqual(why, "")
        self.assertEqual(X.lint(HERE, widget["needs"]), [])
        self.assertFalse(next(s for s in widget["settings"] if s["key"] == "readings")["default"],
                         "fetching the readings is off until the user turns it on")

    def test_service_computes_the_day_and_takes_readings(self):
        lit = self.service({"readings": True})
        # The stand-in clock is fixed at 2026-11-11: Saint Martin of Tours.
        self.assertEqual(lit.property("dateKey"), "2026-11-11")
        self.assertEqual(lit.property("pillText"), "Saint Martin of Tours, Bishop")
        self.assertEqual(lit.property("seasonPhrase"), "220th day of Ordinary Time")
        self.assertEqual(lit.property("swatchColor").name().upper(), "#E8E2D4")
        # No cache yet: it fetches (the test harness answers every fetch
        # with a failure, TENEBRAE_EXTENSIONS_FETCH=off) and says so.
        self.cache_view().simulate(None)
        self.pump()
        self.assertEqual(lit.property("readingsState"), "error")
        self.assertEqual(lit.property("readingsError"), "Could not reach the readings feed.")
        self.assertTrue(self.js(lit, "ingest", SAMPLE))
        self.js(lit, "updateState")
        self.assertEqual(lit.property("readingsState"), "ready")
        self.assertEqual(self.val(lit, "readings")["title"], "Memorial of Saint Martin of Tours, Bishop")
        path, text = qs.FileView.written[-1]
        self.assertTrue(path.endswith("/extensions/liturgy/readings.json"))
        self.assertIn('"2026-11-11"', text)
        self.assertNoQmlWarnings()

    def test_readings_are_off_by_default(self):
        lit = self.service()
        self.cache_view().simulate(None)
        self.pump()
        self.assertEqual(lit.property("readingsState"), "off")
        self.assertFalse(lit.property("fetching"))
        self.assertNoQmlWarnings()

    def test_cached_readings_are_used_without_fetching(self):
        lit = self.service({"readings": True})
        cached = json.dumps({"version": 1, "items": [
            {"date": "2026-11-11", "title": "Cached", "link": "https://bible.usccb.org/bible/readings/111126.cfm",
             "sections": [{"label": "Gospel", "citation": "Luke 17:7-10", "text": "Text."}], "notice": ""},
            {"date": "bad"}, "junk"]})
        self.cache_view().simulate_loaded(cached)
        self.pump()
        self.assertEqual(lit.property("readingsState"), "ready")
        self.assertFalse(lit.property("fetching"))
        self.assertEqual(self.val(lit, "readings")["title"], "Cached")
        self.assertEqual(qs.FileView.written, [], "a cache hit writes nothing")
        self.assertNoQmlWarnings()

    def test_settings_change_the_pill(self):
        lit = self.service({"showMemorials": False, "text": "week"})
        self.assertEqual(lit.property("pillText"), "Wednesday, 32nd week of Ordinary Time")
        host = self.load({"showMemorials": True})
        self.assertIs(host.property("corner").property("service"), lit, "a setting never rebuilds the widget")
        self.assertEqual(lit.property("pillText"), "Saint Martin of Tours, Bishop")
        host = self.load(enabled=[])
        self.assertIsNone(host.property("corner"))

    def test_pill_and_panel_dock_in_the_corner(self):
        settings = self.single("qs.services", "SettingsStore")
        settings.setProperty("values", {"appearance": {"animations": False}, "taskbar": {"length": "fit"}})
        self.load()
        mon = qs.HyprlandMonitor("DP-1")
        scene = self.create("""import QtQuick
import Quickshell.Hyprland
import qs.taskbar
import qs.services
Item {
 id: scene
 required property HyprlandMonitor monitor
 width: 1920; height: 640
 property var output: ({name: "DP-1", width: 1920, height: 640})
 TaskbarCanvas { objectName: "canvas"; anchors.fill: parent; monitor: scene.monitor; screen: scene.output }
 function showLiturgy(): void {
   Popouts.dockWidth = 352; Popouts.dockX = 36; Popouts.dockHeight = 363; Popouts.dockReveal = 1;
   Popouts.open("widget", output, -1, null);
 }
 function sceneX(item: Item): real { return item.mapToItem(scene, 0, 0).x; }
}""", {"monitor": mon})
        self.pump(50)
        side = scene.findChild(base.QObject, "cornerWidgetPill")
        text = scene.findChild(base.QObject, "liturgyText")
        self.assertTrue(side.property("visible"))
        self.assertEqual(text.property("text"), "Saint Martin of Tours, Bishop")
        # The season's sign: a green leaf in Ordinary Time, though Saint
        # Martin's own colour is white.
        sign = scene.findChild(base.QObject, "liturgySeasonSign")
        self.assertTrue(sign.property("visible"))
        self.assertEqual(self.js(sign, "layerColor", 0).name().upper(), "#8AA676")
        button = scene.findChild(base.QObject, "cornerWidgetButton")
        button_x = self.js(scene, "sceneX", button)
        self.js(scene, "showLiturgy")
        self.pump(400)
        self.assertAlmostEqual(self.js(scene, "sceneX", button), button_x, delta=0.5)
        self.assertTrue(side.property("attached"))
        self.assertGreaterEqual(side.property("width"), 352 + side.property("height") - 1)
        self.assertNoQmlWarnings()

    def test_season_signs(self):
        lit = self.service()
        expected = {"advent": ("#9C84B6", "purple", 1), "christmas": ("#8AA676", "white", 2),
                    "ordinary": ("#8AA676", "green", 1), "easter": ("#B49A68", "white", 1),
                    "pentecost": ("#C76A5E", "red", 1), "lent": ("#C98C9A", "rose", 1),
                    "triduum": ("#C76A5E", "red", 1)}
        for season, (ink, colour, layers) in expected.items():
            paths = self.js(lit, "seasonGlyph", season, colour)
            self.assertEqual(len(paths), layers, season)
            # Every sign is path data, never text in a font (a stale
            # installed font drew garbage in its place, 2026-12-02).
            self.assertTrue(all(p["path"].startswith("M") for p in paths), season)
            first = paths[0]["color"]
            self.assertEqual((first if isinstance(first, str) else first.name()).upper(), ink, season)
        # Christmas is drawn holly: green leaves, red berries.
        berries = self.js(lit, "seasonGlyph", "christmas", "white")[1]["color"]
        self.assertEqual((berries if isinstance(berries, str) else berries.name()).upper(), "#C76A5E")
        self.assertEqual(self.js(lit, "seasonGlyph", "", ""), [])

    def test_marks(self):
        host = self.load()
        probe = self.create("""import QtQuick
import qs.sdk
QtObject {
 function mark(y: int, m: int, d: int): var { return ExtensionHost.markFor(new Date(y, m - 1, d)); }
 function headline(y: int, m: int, d: int): var { return ExtensionHost.headlineFor(new Date(y, m - 1, d)); }
 function lock(y: int, m: int, d: int): var { return ExtensionHost.lockLineFor(new Date(y, m - 1, d)); }
}""")
        self.assertIsNotNone(host)
        immaculate = self.js(probe, "mark", 2026, 12, 8)
        self.assertEqual(immaculate["dot"], "warning", "a holy day of obligation")
        self.assertTrue(immaculate["label"].startswith("The Immaculate Conception"))
        self.assertEqual(self.js(probe, "mark", 2026, 11, 22)["dot"], "accent")
        self.assertIsNone(self.js(probe, "mark", 2026, 11, 18), "a weekday with an optional memorial")
        self.assertEqual(self.js(probe, "headline", 2026, 11, 11)["text"], "Saint Martin of Tours, Bishop")
        self.assertEqual(self.js(probe, "headline", 2026, 11, 11)["extensionId"], "liturgy")
        line = self.js(probe, "lock", 2026, 11, 11)
        self.assertEqual(line["text"], "Saint Martin of Tours, Bishop · Memorial")
        self.assertEqual(len(line["glyph"]), 1)
        self.assertNoQmlWarnings()

    def test_panel_content(self):
        host = self.load({"readings": True})
        lit = host.property("corner").property("service")
        content = self.create("""import QtQuick
import qs.sdk
Loader {
 width: 352
 Component.onCompleted: setSource(ExtensionHost.corner.entry.panel, { extension: ExtensionHost.corner })
}""")
        self.pump()
        panel = content.property("item")
        title = panel.findChild(base.QObject, "liturgyTitle")
        self.assertEqual(title.property("text"), "Saint Martin of Tours, Bishop")
        sub = panel.findChild(base.QObject, "liturgySubtitle")
        self.assertEqual(sub.property("text"), "Memorial · White")
        rows = {}

        def walk(item):
            for c in item.childItems():
                if c.objectName() in ("liturgySeasonRow", "liturgySundayRow"):
                    rows[c.objectName()] = c
                walk(c)

        walk(panel)
        season = rows["liturgySeasonRow"]
        self.assertEqual((season.property("season"), season.property("colorName")), ("ordinary", "green"))
        self.assertEqual(rows["liturgySundayRow"].property("season"), "ordinary")
        self.assertEqual(panel.findChild(base.QObject, "liturgyCycles").property("text"),
                         "Sunday cycle A · Weekday cycle II")
        self.assertEqual(panel.property("sectionCount"), 0)
        self.js(lit, "ingest", SAMPLE)
        self.js(lit, "updateState")
        self.pump()
        self.assertEqual(panel.property("sectionCount"), 4)
        self.assertFalse(panel.findChild(base.QObject, "readingsStatus").property("visible"))
        self.assertIn("copyright", panel.findChild(base.QObject, "readingsNotice").property("text"))
        self.assertNoQmlWarnings()


if __name__ == "__main__":
    unittest.main(verbosity=2)
