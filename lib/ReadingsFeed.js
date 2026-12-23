// Parses the USCCB daily readings RSS feed (https://bible.usccb.org/readings.rss)
// into plain data. The feed is RSS 2.0; each <item> is one day:
//
//   <title>Monday of the Thirty-third Week in Ordinary Time</title>
//   <link>https://bible.usccb.org/bible/readings/111626.cfm</link>
//   <description> escaped HTML: for each reading an <h4> holding its name
//     ("Reading 1", "Responsorial Psalm", "Alleluia", "Gospel", "Or") and a
//     link whose text is the citation, then <div class="poetry"><p>text</p>
//     </div>; then a list of other Masses of the day, "- - -" and the
//     Lectionary copyright notice. </description>
//
// Everything that comes out is plain text. The shell shows it with
// Text.PlainText, so markup in the feed can never become live content.
.pragma library

var ENTITIES = { amp: "&", lt: "<", gt: ">", quot: "\"", apos: "'", nbsp: " ", rsquo: "’", lsquo: "‘",
    rdquo: "”", ldquo: "“", mdash: "—", ndash: "–", hellip: "…" };

function decodeEntities(s) {
    return s.replace(/&(#x[0-9a-fA-F]+|#[0-9]+|[a-zA-Z]+);/g, function (all, e) {
        if (e.charAt(0) === "#") {
            var code = e.charAt(1) === "x" || e.charAt(1) === "X" ? parseInt(e.slice(2), 16) : parseInt(e.slice(1), 10);
            return isFinite(code) && code > 0 && code < 0x110000 ? String.fromCodePoint(code) : "";
        }
        return ENTITIES.hasOwnProperty(e) ? ENTITIES[e] : all;
    });
}

// The text inside <tag>...</tag> (first match), CDATA unwrapped, or "".
function element(xml, tag) {
    var m = new RegExp("<" + tag + "(?:\\s[^>]*)?>([\\s\\S]*?)</" + tag + ">").exec(xml);
    if (!m)
        return "";
    var v = m[1].trim();
    var cdata = /^<!\[CDATA\[([\s\S]*)\]\]>$/.exec(v);
    return cdata ? cdata[1] : decodeEntities(v);
}

// HTML fragment -> plain text keeping line and paragraph breaks.
function htmlToText(html) {
    var s = html
        .replace(/<(script|style)\b[\s\S]*?<\/\1\s*>/gi, "")
        .replace(/<br\s*\/?>/gi, "\n")
        .replace(/<\/p>/gi, "\n\n")
        .replace(/<\/(div|li|h\d)>/gi, "\n")
        .replace(/<[^>]*>/g, "");
    s = decodeEntities(s)
        .replace(/[ \t ]+/g, " ")
        .replace(/ *\n */g, "\n")
        .replace(/\n{3,}/g, "\n\n");
    return s.trim();
}

function oneLine(s) { return htmlToText(s).replace(/\s+/g, " ").trim(); }

// "…/readings/111626.cfm" -> "2026-11-16"; "" when the link is not a day page.
function dateFromLink(link) {
    var m = /\/readings\/(\d{2})(\d{2})(\d{2})(?:-[A-Za-z0-9-]+)?\.cfm/.exec(link);
    return m ? "20" + m[3] + "-" + m[1] + "-" + m[2] : "";
}

// One item's description -> { sections: [{ label, citation, text }], notice }
function parseDescription(html) {
    var body = html;
    var notice = "";
    var cut = body.search(/-\s*-\s*-/);
    if (cut >= 0) {
        notice = oneLine(body.slice(cut).replace(/^-\s*-\s*-/, ""));
        body = body.slice(0, cut);
    }
    // Other Masses of the day ("Readings for the Optional Memorial of …").
    body = body.replace(/<ul[^>]*class="nested"[\s\S]*?<\/ul>/gi, "");
    var sections = [];
    var parts = body.split(/<h4[^>]*>/i);
    for (var i = 1; i < parts.length; i++) {
        var end = parts[i].search(/<\/h4>/i);
        if (end < 0)
            continue;
        var head = parts[i].slice(0, end);
        var link = /<a\b[^>]*>([\s\S]*?)<\/a>/i.exec(head);
        var label = oneLine(link ? head.slice(0, link.index) : head);
        var citation = link ? oneLine(link[1]) : "";
        var text = htmlToText(parts[i].slice(end + 5));
        if (label === "" && citation === "")
            continue;
        sections.push({ label: label, citation: citation, text: text });
    }
    return { sections: sections, notice: notice };
}

// The whole feed -> [{ date: "YYYY-MM-DD", title, link, sections, notice }],
// skipping items it cannot date. Never throws on malformed input.
function parse(xml) {
    var out = [];
    if (typeof xml !== "string")
        return out;
    xml = xml.replace(/<!--[\s\S]*?-->/g, "");
    var re = /<item\b[^>]*>([\s\S]*?)<\/item>/g;
    var m;
    while ((m = re.exec(xml)) !== null) {
        var itemXml = m[1];
        var link = element(itemXml, "link").trim();
        var date = dateFromLink(link);
        if (date === "")
            continue;
        var d = parseDescription(element(itemXml, "description"));
        out.push({ date: date, title: oneLine(element(itemXml, "title")), link: link, sections: d.sections, notice: d.notice });
    }
    return out;
}
