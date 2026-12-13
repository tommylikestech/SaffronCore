// Original SaffronCore presentation. GPL-3.0-or-later.
import QtQuick
import QtQuick.Controls.Basic

ComboBox {
    id: control
    implicitHeight: 44
    implicitWidth: 280
    font.family: "Inter"
    font.pixelSize: 13
    leftPadding: 16
    rightPadding: 36
    focusPolicy: Qt.StrongFocus
    contentItem: Text {
        text: control.displayText
        textFormat: Text.PlainText; renderType: Text.NativeRendering
        font: control.font
        color: "#f4f0ed"
        verticalAlignment: Text.AlignVCenter
        elide: Text.ElideRight
    }
    indicator: Text {
        text: "⌄"
        color: "#dfc6b3"
        font.pixelSize: 18
        x: control.width - width - 14
        anchors.verticalCenter: parent.verticalCenter
    }
    background: Rectangle {
        radius: 13
        color: "#e620293e"
        border.width: control.visualFocus ? 2 : 1
        border.color: control.visualFocus ? "#ffe1b9" : "#46516a"
    }
    delegate: ItemDelegate {
        width: control.width
        text: control.textRole ? (model[control.textRole] || model.name || "") : modelData
        font: control.font
        highlighted: control.highlightedIndex === index
        contentItem: Text {
            text: parent.text
            textFormat: Text.PlainText; renderType: Text.NativeRendering
            font: control.font
            color: "#f4f0ed"
            verticalAlignment: Text.AlignVCenter
            elide: Text.ElideRight
        }
        background: Rectangle { color: parent.highlighted ? "#48536c" : "#20293e"; radius: 8 }
    }
    popup: Popup {
        y: control.height + 4
        width: control.width
        padding: 5
        implicitHeight: Math.min(contentItem.implicitHeight + 10, 260)
        contentItem: ListView {
            clip: true
            implicitHeight: contentHeight
            model: control.popup.visible ? control.delegateModel : null
            currentIndex: control.highlightedIndex
            ScrollIndicator.vertical: ScrollIndicator { }
        }
        background: Rectangle { color: "#20293e"; radius: 14; border.color: "#56627b" }
    }
}
