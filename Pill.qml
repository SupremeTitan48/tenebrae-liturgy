// The liturgy pill's content: the season's sign in the season's colour (a
// candle in Advent, holly at Christmas, a leaf in Ordinary Time, a cross in
// Lent and the Triduum, the rising sun at Easter, a flame at Pentecost) and
// either the day's celebration ("Saint Elizabeth of Hungary, Religious") or
// its place in the season ("226th day of Ordinary Time"). Tenebrae draws the
// pill around it and opens the panel (Panel.qml) on a click.
import QtQuick
import qs.sdk

SdkPillContent {
    id: root

    readonly property var service: root.extension?.service ?? null
    readonly property var day: root.service?.day ?? null
    readonly property bool named: root.day?.named ?? false

    wanted: root.service?.wanted ?? false
    tooltip: root.day ? root.day.celebration.name + (root.named ? "\n" + root.service.seasonPhrase : "") : ""
    implicitWidth: sign.implicitWidth + row.spacing + Math.ceil(feastName.implicitWidth)
        + (root.named ? row.spacing + rank.width : 0)
    implicitHeight: Math.max(sign.implicitHeight, feastName.implicitHeight)

    Row {
        id: row
        anchors.fill: parent
        spacing: Sdk.theme.space.md

        // The season's sign; the day's own colour (a martyr's red) is in
        // the panel.
        SdkGlyph {
            id: sign
            objectName: "liturgySeasonSign"
            anchors.verticalCenter: parent.verticalCenter
            size: 18
            paths: root.service && root.day ? root.service.seasonGlyph(root.day.seasonIcon, root.day.seasonColor) : []
        }
        SdkText {
            id: feastName
            objectName: "liturgyText"
            anchors.verticalCenter: parent.verticalCenter
            width: Math.max(0, row.width - sign.width - row.spacing - (rank.visible ? rank.width + row.spacing : 0))
            // The day's name in the serif italic, as in the panel.
            role: "pillName"
            font.italic: true
            text: root.service?.pillText ?? ""
            color: root.panelOpen ? Sdk.theme.colors.selectedContent : Sdk.theme.colors.surfaceContent
        }
        SdkText {
            id: rank
            anchors.verticalCenter: parent.verticalCenter
            width: Math.ceil(implicitWidth)
            visible: root.named
            text: root.service?.rankLabel ?? ""
            role: "label"
            muted: true
        }
    }
}
