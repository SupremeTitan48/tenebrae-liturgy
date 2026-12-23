// The liturgical day in the Roman Rite (General Roman Calendar of the 1969
// Missal), computed offline: season, week, the day's celebration, colour and
// the Sunday and weekday lectionary cycles.
//
// The Proper of Time (Advent, Christmas, Lent, the Triduum, Easter, Ordinary
// Time and their Sundays and solemnities) is computed here. Saints' days
// come from SanctoraleData.js (generated from romcal). Precedence follows
// the Table of Liturgical Days in the General Norms for the Liturgical Year
// and the Calendar (GNLY 59): a lower number wins.
//
// Known simplifications (docs/liturgy.md): no diocesan or religious-order
// propers; a solemnity impeded by a higher day moves to the next free day,
// which covers the cases the Norms give but not one-off decisions by the
// Holy See (2022 anticipated the Nativity of John the Baptist to June 23).
.pragma library
.import "SanctoraleData.js" as Data

var DAY_MS = 86400000;

// --- day numbers -------------------------------------------------------------
// A day number counts days since 1970-01-01 in the civil calendar. Using UTC
// for the arithmetic keeps daylight-saving changes out of it.

function dayNumber(y, m, d) { return Math.round(Date.UTC(y, m - 1, d) / DAY_MS); }
function fromDate(date) { return dayNumber(date.getFullYear(), date.getMonth() + 1, date.getDate()); }
function parts(n) {
    var t = new Date(n * DAY_MS);
    return { year: t.getUTCFullYear(), month: t.getUTCMonth() + 1, day: t.getUTCDate() };
}
// 0 = Sunday ... 6 = Saturday. 1970-01-01 was a Thursday.
function weekday(n) { return ((n + 4) % 7 + 7) % 7; }

// Gregorian Easter Sunday (anonymous Gregorian algorithm, "Meeus/Jones/Butcher").
function easter(y) {
    var a = y % 19, b = Math.floor(y / 100), c = y % 100;
    var d = Math.floor(b / 4), e = b % 4, f = Math.floor((b + 8) / 25);
    var g = Math.floor((b - f + 1) / 3);
    var h = (19 * a + b - d - g + 15) % 30;
    var i = Math.floor(c / 4), k = c % 4;
    var l = (32 + 2 * e + 2 * i - h - k) % 7;
    var m = Math.floor((a + 11 * h + 22 * l) / 451);
    var month = Math.floor((h + l - 7 * m + 114) / 31);
    var day = (h + l - 7 * m + 114) % 31 + 1;
    return dayNumber(y, month, day);
}

// --- options -------------------------------------------------------------------

function normalize(options) {
    var o = options || {};
    var cal = o.calendar === "general" ? "general" : "united-states";
    // The calendar's own practice unless set: the United States moves all
    // three to Sunday; the General Roman Calendar keeps their own days.
    var us = cal === "united-states";
    return {
        calendar: cal,
        epiphanyOnSunday: o.epiphanyOnSunday === undefined ? us : !!o.epiphanyOnSunday,
        ascensionOnSunday: o.ascensionOnSunday === undefined ? us : !!o.ascensionOnSunday,
        corpusChristiOnSunday: o.corpusChristiOnSunday === undefined ? us : !!o.corpusChristiOnSunday
    };
}

// --- key dates of one civil year -------------------------------------------

function keyDates(y, o) {
    var e = easter(y);
    var christmas = dayNumber(y, 12, 25);
    var advent4 = christmas - (weekday(christmas) === 0 ? 7 : weekday(christmas));
    var jan2 = dayNumber(y, 1, 2), jan6 = dayNumber(y, 1, 6);
    var epiphany = o.epiphanyOnSunday ? jan2 + (7 - weekday(jan2)) % 7 : jan6;
    // Baptism: the Sunday after January 6; when Epiphany is kept on Sunday
    // the 7th or 8th, the Monday after it.
    var baptism = (o.epiphanyOnSunday && epiphany > jan6) ? epiphany + 1
        : (o.epiphanyOnSunday ? epiphany + 7 : jan6 + (7 - weekday(jan6)));
    var pentecost = e + 49;
    return {
        year: y,
        easter: e,
        ashWednesday: e - 46,
        palmSunday: e - 7,
        holyThursday: e - 3,
        goodFriday: e - 2,
        holySaturday: e - 1,
        divineMercySunday: e + 7,
        ascension: o.ascensionOnSunday ? e + 42 : e + 39,
        pentecost: pentecost,
        maryMotherOfTheChurch: pentecost + 1,
        trinity: pentecost + 7,
        corpusChristi: o.corpusChristiOnSunday ? pentecost + 14 : pentecost + 11,
        sacredHeart: pentecost + 19,
        immaculateHeartOfMary: pentecost + 20,
        advent1: advent4 - 21,
        christKing: advent4 - 28,
        christmas: christmas,
        epiphany: epiphany,
        baptism: baptism,
        // Holy Family: the Sunday within the Christmas octave, or December 30
        // when Christmas is a Sunday.
        holyFamily: weekday(christmas) === 0 ? dayNumber(y, 12, 30) : christmas + (7 - weekday(christmas)),
        maryMotherOfGod: dayNumber(y, 1, 1)
    };
}

var cache = {};
function keys(y, o) {
    var id = y + ":" + o.epiphanyOnSunday + o.ascensionOnSunday + o.corpusChristiOnSunday;
    if (!cache[id])
        cache[id] = keyDates(y, o);
    return cache[id];
}

// --- words -----------------------------------------------------------------------

var UNITS = ["", "first", "second", "third", "fourth", "fifth", "sixth", "seventh", "eighth", "ninth", "tenth",
    "eleventh", "twelfth", "thirteenth", "fourteenth", "fifteenth", "sixteenth", "seventeenth", "eighteenth", "nineteenth"];
var TENS = ["", "", "twent", "thirt", "fort", "fift", "sixt", "sevent", "eight", "ninet"];
var CARDINAL_UNITS = ["", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine"];

function capitalize(s) { return s.charAt(0).toUpperCase() + s.slice(1); }

// "first" ... "ninety-ninth"; liturgical day names spell ordinals out.
function ordinalWord(n) {
    if (n < 20) return UNITS[n];
    var t = Math.floor(n / 10), u = n % 10;
    return u === 0 ? TENS[t] + "ieth" : TENS[t] + "y-" + UNITS[u];
}

// "1st", "22nd", "113th"
function ordinalNumber(n) {
    var s = ["th", "st", "nd", "rd"], v = n % 100;
    return n + (s[(v - 20) % 10] || s[v] || s[0]);
}

var WEEKDAYS = ["Sunday", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"];
var MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"];

var SEASONS = {
    advent: "Advent",
    christmas: "Christmas Time",
    ordinary: "Ordinary Time",
    lent: "Lent",
    triduum: "Paschal Triduum",
    easter: "Easter Time"
};

// The usual short form, as in "12th day of Advent".
var SEASON_SHORT = {
    advent: "Advent",
    christmas: "Christmas",
    ordinary: "Ordinary Time",
    lent: "Lent",
    triduum: "the Triduum",
    easter: "Easter"
};

// The colour of each season (its Sundays and weekdays). The season icon in
// the pill and the panel is drawn in it; see seasonColorFor().
var SEASON_COLORS = {
    advent: "purple",
    christmas: "white",
    ordinary: "green",
    lent: "purple",
    triduum: "purple",
    easter: "white"
};

// The season's own colour for day n, from its Proper of Time day `item`:
// the season colour, except where the season's own days change it: rose on
// Gaudete and Laetare Sundays, red on Palm Sunday and Pentecost, and each
// day of the Triduum (white, red, violet). A saint's or a feast's colour
// (a martyr's red in Ordinary Time) stays the day's colour, not the
// season's.
function seasonColorFor(season, item) {
    var c = item ? item.color : "";
    if (season === "triduum" || c === "rose" || c === "red")
        return c;
    return SEASON_COLORS[season] || "";
}

// The icon key for the season: the season itself, or "pentecost" on
// Pentecost Sunday (it closes Easter Time with its own colour and sign).
function seasonIconFor(season, item) {
    if (item && item.id === "pentecost_sunday")
        return "pentecost";
    return season;
}

// --- Proper of Time ---------------------------------------------------------

function item(id, name, precedence, rank, color, extra) {
    var it = { id: id, name: name, precedence: precedence, rank: rank, color: color, proper: "time" };
    for (var k in extra || {})
        it[k] = extra[k];
    return it;
}

// The season, week, day-of-season and the Proper of Time's own day for n.
function properOfTime(n, o) {
    var p = parts(n), y = p.year, dow = weekday(n);
    var k = keys(y, o), prev = keys(y - 1, o);
    var wd = WEEKDAYS[dow];
    var r = { season: "", week: 0, seasonDay: 0, item: null };

    // Christmas Time runs from December 25 to the Baptism of the Lord.
    var christmasStart = n >= k.christmas ? k.christmas : prev.christmas;
    if (n >= k.christmas || n <= k.baptism) {
        r.season = "christmas";
        r.seasonDay = n - christmasStart + 1;
        var kk = n >= k.christmas ? k : prev; // year whose Christmas began it
        var nk = n >= k.christmas ? keys(y + 1, o) : k; // year of its January
        if (n === kk.christmas)
            r.item = item("nativity_of_the_lord", "The Nativity of the Lord (Christmas)", 2, "solemnity", "white");
        else if (n === kk.holyFamily)
            r.item = item("holy_family", "The Holy Family of Jesus, Mary and Joseph", 5, "feast", "white");
        else if (n === nk.maryMotherOfGod)
            r.item = item("mary_mother_of_god", "Solemnity of Mary, the Holy Mother of God", 3, "solemnity", "white");
        else if (n === nk.epiphany)
            r.item = item("epiphany_of_the_lord", "The Epiphany of the Lord", 2, "solemnity", "white");
        else if (n === nk.baptism)
            r.item = item("baptism_of_the_lord", "The Baptism of the Lord", 5, "feast", "white");
        else if (n - kk.christmas <= 7)
            r.item = item("christmas_octave_" + (n - kk.christmas + 1),
                capitalize(ordinalWord(n - kk.christmas + 1)) + " Day within the Octave of the Nativity of the Lord",
                9, "weekday", "white");
        else if (dow === 0)
            r.item = item("second_sunday_after_christmas", "Second Sunday after the Nativity", 6, "sunday", "white");
        else if (n < nk.epiphany)
            r.item = item("christmas_weekday", wd + ", " + MONTHS[p.month - 1] + " " + p.day, 13, "weekday", "white");
        else
            r.item = item("christmas_weekday", wd + " after the Epiphany", 13, "weekday", "white");
        return r;
    }

    // Advent: the First Sunday of Advent to December 24.
    if (n >= k.advent1) {
        r.season = "advent";
        r.seasonDay = n - k.advent1 + 1;
        r.week = Math.floor((n - k.advent1) / 7) + 1;
        if (dow === 0)
            r.item = item("advent_sunday_" + r.week, capitalize(ordinalWord(r.week)) + " Sunday of Advent", 2, "sunday",
                r.week === 3 ? "rose" : "purple");
        else if (p.month === 12 && p.day >= 17)
            r.item = item("advent_privileged_weekday", wd + ", December " + p.day, 9, "weekday", "purple");
        else
            r.item = item("advent_weekday", wd + " of the " + capitalize(ordinalWord(r.week)) + " Week of Advent", 13, "weekday", "purple");
        return r;
    }

    // Lent: Ash Wednesday to Holy Thursday (until the evening Mass).
    if (n >= k.ashWednesday && n < k.holyThursday) {
        r.season = "lent";
        r.seasonDay = n - k.ashWednesday + 1;
        var lent1 = k.ashWednesday + 4;
        r.week = n < lent1 ? 0 : Math.floor((n - lent1) / 7) + 1;
        if (n === k.ashWednesday)
            r.item = item("ash_wednesday", "Ash Wednesday", 2, "weekday", "purple", { named: true });
        else if (n === k.palmSunday)
            r.item = item("palm_sunday", "Palm Sunday of the Passion of the Lord", 2, "sunday", "red");
        else if (n > k.palmSunday)
            r.item = item("holy_week_" + dow, wd + " of Holy Week", 2, "weekday", "purple", { named: true });
        else if (r.week === 0)
            r.item = item("after_ash_wednesday", wd + " after Ash Wednesday", 9, "weekday", "purple");
        else if (dow === 0)
            r.item = item("lent_sunday_" + r.week, capitalize(ordinalWord(r.week)) + " Sunday of Lent", 2, "sunday",
                r.week === 4 ? "rose" : "purple");
        else
            r.item = item("lent_weekday", wd + " of the " + capitalize(ordinalWord(r.week)) + " Week of Lent", 9, "weekday", "purple");
        return r;
    }

    // The Paschal Triduum: Holy Thursday evening to Easter Sunday. Easter
    // Sunday is counted as the first day of Easter Time below.
    if (n >= k.holyThursday && n < k.easter) {
        r.season = "triduum";
        r.seasonDay = n - k.holyThursday + 1;
        if (n === k.holyThursday)
            r.item = item("holy_thursday", "Thursday of the Lord’s Supper (Holy Thursday)", 1, "triduum", "white");
        else if (n === k.goodFriday)
            r.item = item("good_friday", "Friday of the Passion of the Lord (Good Friday)", 1, "triduum", "red");
        else
            r.item = item("holy_saturday", "Holy Saturday", 1, "triduum", "purple");
        return r;
    }

    // Easter Time: Easter Sunday to Pentecost (50 days).
    if (n >= k.easter && n <= k.pentecost) {
        r.season = "easter";
        r.seasonDay = n - k.easter + 1;
        r.week = Math.floor((n - k.easter) / 7) + 1;
        if (n === k.easter)
            r.item = item("easter_sunday", "Easter Sunday of the Resurrection of the Lord", 1, "solemnity", "white");
        else if (n < k.divineMercySunday)
            r.item = item("easter_octave", wd + " within the Octave of Easter", 2, "weekday", "white", { named: true });
        else if (n === k.divineMercySunday)
            r.item = item("divine_mercy_sunday", "Second Sunday of Easter (Sunday of Divine Mercy)", 2, "sunday", "white");
        else if (n === k.ascension)
            r.item = item("ascension_of_the_lord", "The Ascension of the Lord", 2, "solemnity", "white");
        else if (n === k.pentecost)
            r.item = item("pentecost_sunday", "Pentecost Sunday", 2, "solemnity", "red");
        else if (dow === 0)
            r.item = item("easter_sunday_" + r.week, capitalize(ordinalWord(r.week)) + " Sunday of Easter", 2, "sunday", "white");
        else
            r.item = item("easter_weekday", wd + " of the " + capitalize(ordinalWord(r.week)) + " Week of Easter", 13, "weekday", "white");
        return r;
    }

    // Ordinary Time: after the Baptism of the Lord to the day before Ash
    // Wednesday, and after Pentecost to the day before Advent. Weeks run on
    // across the break (counted back from the 34th before Advent), and so
    // does the day count: Monday of the first week is day 1.
    r.season = "ordinary";
    if (n < k.ashWednesday) {
        var ref = k.baptism - weekday(k.baptism); // Sunday of the first week
        r.week = Math.floor((n - ref) / 7) + 1;
    } else {
        r.week = 34 - Math.floor((k.advent1 - n - 1) / 7);
    }
    r.seasonDay = 7 * (r.week - 1) + dow;
    if (n === k.trinity)
        r.item = item("most_holy_trinity", "The Most Holy Trinity", 3, "solemnity", "white");
    else if (n === k.corpusChristi)
        r.item = item("most_holy_body_and_blood_of_christ", "The Most Holy Body and Blood of Christ (Corpus Christi)", 3, "solemnity", "white");
    else if (n === k.sacredHeart)
        r.item = item("most_sacred_heart_of_jesus", "The Most Sacred Heart of Jesus", 3, "solemnity", "white");
    else if (n === k.christKing)
        r.item = item("christ_the_king", "Our Lord Jesus Christ, King of the Universe", 3, "solemnity", "white");
    else if (dow === 0)
        r.item = item("ordinary_sunday_" + r.week, capitalize(ordinalWord(r.week)) + " Sunday in Ordinary Time", 6, "sunday", "green");
    else
        r.item = item("ordinary_weekday", wd + " of the " + capitalize(ordinalWord(r.week)) + " Week in Ordinary Time", 13, "weekday", "green");
    return r;
}

// --- Proper of Saints ----------------------------------------------------------

// Where a saint's day falls in civil year y, before the general transfer
// rule: its date, a named rule, or an nth weekday of a month, then its
// own exceptions (data from romcal).
function baseDate(entry, y, o) {
    var k = keys(y, o);
    var n;
    if (entry.rule)
        n = k[entry.rule];
    else if (entry.dayOfWeek !== undefined) {
        var first = dayNumber(y, entry.month, 1);
        n = first + (entry.dayOfWeek - weekday(first) + 7) % 7 + 7 * (entry.nth - 1);
    } else
        n = dayNumber(y, entry.month, entry.day);
    if (n === undefined)
        return null;
    var exceptions = entry.exceptions || [];
    for (var i = 0; i < exceptions.length; i++) {
        var ex = exceptions[i], hit = false;
        if (ex.ifIsDayOfWeek !== undefined)
            hit = weekday(n) === ex.ifIsDayOfWeek;
        else if (ex.ifIsBetween) {
            var from = k[ex.ifIsBetween.from.dateFn], to = k[ex.ifIsBetween.to.dateFn];
            hit = ex.ifIsBetween.inclusive ? n >= from && n <= to : n > from && n < to;
        }
        if (!hit)
            continue;
        var s = ex.setDate || {};
        if (s.dateFn)
            n = k[s.dateFn];
        n += (s.addDay || 0) - (s.subtractDay || 0);
        break;
    }
    return n;
}

function saintItem(entry) {
    return {
        id: entry.id,
        name: entry.name,
        precedence: entry.precedence,
        rank: entry.rank,
        color: entry.color || "white",
        proper: "saints"
    };
}

// The year's saints' days by day number, with impeded solemnities moved to
// the next day free of a higher-ranking day (GNLY 60).
var yearCache = {};
function saintsOfYear(y, o) {
    var id = o.calendar + ":" + y + ":" + o.epiphanyOnSunday + o.ascensionOnSunday + o.corpusChristiOnSunday;
    if (yearCache[id])
        return yearCache[id];
    var list = Data.calendars[o.calendar] || Data.calendars.general;
    var byDay = {};
    var solemnities = [];
    for (var i = 0; i < list.length; i++) {
        var n = baseDate(list[i], y, o);
        if (n === null)
            continue;
        if (list[i].precedence <= 4)
            solemnities.push({ n: n, entry: list[i] });
        else
            (byDay[n] = byDay[n] || []).push(saintItem(list[i]));
    }
    solemnities.sort(function (a, b) { return a.n - b.n; });
    var taken = {};
    for (var j = 0; j < solemnities.length; j++) {
        var s = solemnities[j], day = s.n;
        while (properOfTime(day, o).item.precedence <= Math.min(3, s.entry.precedence) || taken[day])
            day++;
        taken[day] = true;
        (byDay[day] = byDay[day] || []).push(saintItem(s.entry));
    }
    // Keep the cache small: the shell asks about a handful of years.
    var idsCached = Object.keys(yearCache);
    if (idsCached.length > 6)
        delete yearCache[idsCached[0]];
    yearCache[id] = byDay;
    return byDay;
}

// --- the liturgical day -----------------------------------------------------------

function sundayCycle(ly) { return ["C", "A", "B"][ly % 3]; }
function weekdayCycle(ly) { return ly % 2 === 1 ? "I" : "II"; }

function pad(v) { return (v < 10 ? "0" : "") + v; }

// USCCB's page for a day's readings (Lectionary for the United States).
function readingsUrl(n) {
    var p = parts(n);
    return "https://bible.usccb.org/bible/readings/" + pad(p.month) + pad(p.day) + pad(p.year % 100) + ".cfm";
}

// Everything the shell shows about one day.
//   date     a JS Date (local civil date is used)
//   options  { calendar: "united-states" | "general", epiphanyOnSunday,
//              ascensionOnSunday, corpusChristiOnSunday }
function describe(date, options) {
    var o = normalize(options);
    var n = fromDate(date);
    var p = parts(n);
    var time = properOfTime(n, o);
    var saints = (saintsOfYear(p.year, o)[n] || []).slice();
    saints.sort(function (a, b) { return a.precedence - b.precedence; });

    var celebration = time.item;
    var optional = [];
    for (var i = 0; i < saints.length; i++) {
        var s = saints[i];
        if (s.precedence < celebration.precedence && (s.precedence <= 8 || s.rank === "memorial"))
            celebration = s;
    }
    for (var j = 0; j < saints.length; j++) {
        var t = saints[j];
        if (t === celebration)
            continue;
        // Optional memorials, and memorials that fall on privileged weekdays
        // (Lent, December 17-24, the Christmas octave), may be kept as
        // optional memorials or commemorations; on Sundays, solemnities,
        // feasts and in Holy Week and the Easter octave they are omitted.
        if (t.precedence >= 10 && celebration.precedence >= 9)
            optional.push({ id: t.id, name: t.name, rank: t.precedence === 12 ? "optional" : "commemoration", color: t.color });
    }

    var k = keys(p.year, o);
    var ly = n >= k.advent1 ? p.year + 1 : p.year;
    var color = celebration.color;
    if (celebration.proper === "time" && celebration.rank === "weekday" && time.season === "lent")
        color = "purple";
    return {
        date: p.year + "-" + pad(p.month) + "-" + pad(p.day),
        season: time.season,
        seasonName: SEASONS[time.season],
        // The season's colour and icon key (seasonColorFor, seasonIconFor).
        seasonColor: seasonColorFor(time.season, time.item),
        seasonIcon: seasonIconFor(time.season, time.item),
        week: time.week,
        seasonDay: time.seasonDay,
        weekday: WEEKDAYS[weekday(n)],
        celebration: celebration,
        // A named day: a solemnity, feast, memorial, Sunday or a day of
        // the Proper of Time with its own name (Ash Wednesday, Holy Week,
        // the Easter octave, the Triduum).
        named: celebration.rank !== "weekday" || !!celebration.named,
        optional: optional,
        color: color,
        sundayCycle: sundayCycle(ly),
        weekdayCycle: weekdayCycle(ly),
        liturgicalYear: ly,
        readingsUrl: readingsUrl(n)
    };
}

// "226th day of Ordinary Time", or with style "week",
// "Tuesday, 33rd week of Ordinary Time".
function seasonPhrase(day, style) {
    var short = SEASON_SHORT[day.season];
    if (style === "week" && day.week > 0 && day.season !== "triduum")
        return day.weekday + ", " + ordinalNumber(day.week) + " week of " + short;
    return ordinalNumber(day.seasonDay) + " day of " + short;
}

// The pill's one line: the day's celebration when it has a name worth
// showing, otherwise the place in the season.
//   style          "day" (default) or "week"
//   showMemorials  name obligatory memorials too (default true)
function pillText(day, style, showMemorials) {
    var c = day.celebration;
    var memorial = c.rank === "memorial";
    if (day.named && (!memorial || showMemorials !== false))
        return shortName(c.name);
    return seasonPhrase(day, style);
}

// "The Most Holy Trinity" -> "Most Holy Trinity"; the long form stays in the panel.
function shortName(name) {
    return name.replace(/^The /, "");
}

var RANK_LABELS = {
    solemnity: "Solemnity",
    feast: "Feast",
    memorial: "Memorial",
    optional: "Optional memorial",
    commemoration: "Commemoration",
    sunday: "Sunday",
    weekday: "Weekday",
    triduum: "Paschal Triduum"
};

function rankLabel(rank) { return RANK_LABELS[rank] || ""; }

var COLOR_LABELS = { white: "White", red: "Red", green: "Green", purple: "Violet", rose: "Rose", black: "Black", gold: "Gold" };
function colorLabel(color) { return COLOR_LABELS[color] || ""; }
