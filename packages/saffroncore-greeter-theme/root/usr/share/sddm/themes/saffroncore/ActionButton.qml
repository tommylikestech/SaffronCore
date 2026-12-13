// Original SaffronCore presentation. GPL-3.0-or-later.
import QtQuick
import QtQuick.Controls.Basic

Button {
    id: control
    property bool prominent: false
    implicitHeight: 44
    implicitWidth: Math.max(44, contentItem.implicitWidth + 32)
    font.family: "Inter"
    font.pixelSize: 14
    hoverEnabled: true
    focusPolicy: Qt.StrongFocus
    contentItem: Text {
        text: control.text
        textFormat: Text.PlainText; renderType: Text.NativeRendering
        font: control.font
        color: control.prominent ? "#181c2b" : "#fff4e6"
        opacity: control.enabled ? 1 : 0.45
        horizontalAlignment: Text.AlignHCenter
        verticalAlignment: Text.AlignVCenter
        elide: Text.ElideRight
    }
    background: Rectangle {
        radius: 14
        color: control.prominent ? (control.down ? "#d29b74" : "#efbb94")
             : control.down ? "#48536c" : control.hovered ? "#303a52" : "#20293e"
        border.width: control.visualFocus ? 2 : 1
        border.color: control.visualFocus ? "#ffe1b9" : "#46516a"
        opacity: control.enabled ? 1 : 0.6
    }
}
