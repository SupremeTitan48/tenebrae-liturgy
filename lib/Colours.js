// The liturgical colours and the season signs in them. Before the liturgy
// became an extension these were Tenebrae's `liturgical` design tokens; they
// live here now, so the desktop itself carries no liturgical colours.
//
// Swatches are the vestment colours (the panel's dot). Ink shades are
// lighter, for signs drawn on the dark glass: white is drawn in gold (white
// on the glass reads as plain text), violet, green and red use the lighter
// shades. In the light scheme the darker swatches read better as ink.
.pragma library
.import "Glyphs.js" as Glyphs

var swatches = {
    white: "#E8E2D4", red: "#A8433A", green: "#5F7A4E", purple: "#6B4F84",
    rose: "#C98C9A", black: "#1A1A1A", gold: "#B49A68"
};
var inks = {
    white: "#B49A68", gold: "#B49A68", red: "#C76A5E", green: "#8AA676",
    purple: "#9C84B6", rose: "#C98C9A"
};

// The vestment colour of a day ("white", "purple", ...), or `fallback`.
function swatch(name, fallback) {
    return swatches[name] || fallback;
}

function ink(name, light, fallback) {
    if (light)
        return swatches[name === "white" ? "gold" : name] || fallback;
    return inks[name] || fallback;
}

// The drawn sign of a season, as SdkGlyph layers.
function shape(season) {
    switch (season) {
    case "advent": return "candle";
    case "christmas": return "holly";
    case "ordinary": return "leaf";
    case "lent":
    case "triduum": return "cross";
    case "easter": return "sunrise";
    case "pentecost": return "flame";
    }
    return "";
}

function seasonGlyph(season, colourName, light, fallback) {
    var s = shape(season);
    if (s === "")
        return [];
    if (s === "holly")
        return [{ path: Glyphs.hollyLeaves, color: ink("green", light, fallback) },
                { path: Glyphs.hollyBerries, color: ink("red", light, fallback) }];
    return [{ path: Glyphs.outlines[s], color: ink(colourName, light, fallback) }];
}
