// The liturgy panel: the day's celebration, its rank, colour and place in
// the season, optional memorials, the lectionary cycles, and the day's Mass
// readings from the USCCB feed (Service.qml). Every text from the feed is
// shown as plain text (SdkText never reads markup).
pragma ComponentBehavior: Bound
import QtQuick
import QtQuick.Layouts
import qs.sdk

SdkPanelContent {
    id: root

    readonly property var service: root.extension?.service ?? null
    readonly property var day: root.service?.day ?? null
    readonly property var readings: root.service?.readings ?? null
    readonly property var theme: Sdk.theme
    readonly property int sectionCount: sectionRepeater.count
    readonly property string link: root.readings ? root.readings.link : (root.day ? root.day.readingsUrl : "")

    function panelOpened(): void {
        root.service?.refresh();
    }

    RowLayout {
        Layout.fillWidth: true
        SdkText { Layout.fillWidth: true; role: "headline"; text: "Today’s feast" }
        SdkText { muted: true; tabular: true; text: Qt.locale().toString(Sdk.now, "ddd d MMM") }
    }

    SdkCard {
        Layout.fillWidth: true
        radius: root.theme.shape.radius.lg
        padding: root.theme.space.lg
        border.width: 0
        ColumnLayout {
            width: parent.width
            spacing: 10

            RowLayout {
                Layout.fillWidth: true
                spacing: 10
                Rectangle {
                    objectName: "liturgyPanelSwatch"
                    implicitWidth: 14
                    implicitHeight: 14
                    radius: 7
                    color: root.service?.swatchColor ?? root.theme.colors.outline
                    border.width: 1
                    border.color: root.theme.colors.outline
                }
                SdkText {
                    objectName: "liturgySubtitle"
                    Layout.fillWidth: true
                    role: "label"
                    muted: true
                    text: [root.service?.rankLabel ?? "", root.service?.colorLabel ?? ""].filter(s => s !== "").join(" · ")
                }
            }

            SdkText {
                objectName: "liturgyTitle"
                Layout.fillWidth: true
                role: "name"
                wrapMode: Text.WordWrap
                elide: Text.ElideNone
                text: root.day ? root.day.celebration.name : ""
            }
        }
    }

    Repeater {
        // Today's place in its season and the coming Sunday, each with its
        // season's sign and colour.
        model: [
            { label: root.service?.seasonPhrase ?? "", season: root.day?.seasonIcon ?? "", color: root.day?.seasonColor ?? "",
                date: "", name: "liturgySeasonRow" },
            { label: root.service?.sunday.celebration.name ?? "", season: root.service?.sunday.seasonIcon ?? "",
                color: root.service?.sunday.seasonColor ?? "",
                date: root.service ? Qt.locale().toString(root.service.nextSunday, "ddd d MMM") : "", name: "liturgySundayRow" }
        ]
        Rectangle {
            id: observance
            required property var modelData
            Layout.fillWidth: true
            implicitHeight: 48
            radius: 24
            color: root.theme.colors.surfaceSecondary
            RowLayout {
                anchors.fill: parent
                anchors.leftMargin: root.theme.space.lg
                anchors.rightMargin: root.theme.space.lg
                spacing: root.theme.space.md
                SdkGlyph {
                    objectName: observance.modelData.name
                    size: 20
                    readonly property string season: observance.modelData.season
                    readonly property string colorName: observance.modelData.color
                    paths: root.service ? root.service.seasonGlyph(season, colorName) : []
                }
                SdkText { Layout.fillWidth: true; text: observance.modelData.label }
                SdkText { role: "label"; muted: true; text: observance.modelData.date }
            }
        }
    }

    SdkIconButton {
        objectName: "readingsLink"
        Layout.fillWidth: true
        visible: root.link !== ""
        symbol: "open_in_new"
        text: "Today’s Mass readings"
        implicitHeight: 48
        checked: true
        onClicked: {
            Sdk.openUrl(root.link);
            Sdk.closePanel();
        }
    }

    SdkText {
        objectName: "liturgyOptional"
        Layout.fillWidth: true
        visible: text !== ""
        role: "label"
        muted: true
        wrapMode: Text.WordWrap
        elide: Text.ElideNone
        text: root.day && root.day.optional.length > 0
            ? root.day.optional.map(o => (o.rank === "commemoration" ? "Commemoration: " : "Optional memorial: ") + o.name).join("\n")
            : ""
    }

    SdkText {
        objectName: "liturgyCycles"
        Layout.fillWidth: true
        role: "label"
        muted: true
        text: root.day ? "Sunday cycle " + root.day.sundayCycle + " · Weekday cycle " + root.day.weekdayCycle : ""
    }

    Rectangle {
        Layout.fillWidth: true
        implicitHeight: 1
        color: root.theme.colors.outline
    }

    // --- readings -----------------------------------------------------------------
    SdkText {
        role: "title"
        text: "Readings"
    }

    SdkText {
        objectName: "readingsStatus"
        Layout.fillWidth: true
        visible: text !== ""
        muted: true
        wrapMode: Text.WordWrap
        elide: Text.ElideNone
        text: {
            switch (root.service?.readingsState ?? "off") {
            case "off": return "Fetching the readings is off. Turn it on in Settings › Extensions › Liturgy.";
            case "loading": return "Loading today's readings…";
            case "pending": return "Today's readings are not in the USCCB feed yet. They will appear when it updates.";
            case "error": return (root.service.readingsError || "Could not load today's readings.") + " Trying again shortly.";
            }
            return "";
        }
    }

    Repeater {
        id: sectionRepeater
        model: root.readings ? root.readings.sections : []

        ColumnLayout {
            id: section
            required property var modelData
            objectName: "readingSection"
            Layout.fillWidth: true
            spacing: root.theme.space.xs

            RowLayout {
                Layout.fillWidth: true
                spacing: root.theme.space.sm
                SdkText {
                    text: section.modelData.label
                    font.weight: root.theme.typography.weight.medium
                }
                SdkText {
                    Layout.fillWidth: true
                    text: section.modelData.citation
                    muted: true
                }
            }
            SdkText {
                Layout.fillWidth: true
                text: section.modelData.text
                wrapMode: Text.WordWrap
                elide: Text.ElideNone
                lineHeight: 1.25
            }
        }
    }

    SdkText {
        objectName: "readingsNotice"
        Layout.fillWidth: true
        visible: root.readings !== null && text !== ""
        role: "label"
        muted: true
        wrapMode: Text.WordWrap
        elide: Text.ElideNone
        text: root.readings ? root.readings.notice : ""
    }

}
