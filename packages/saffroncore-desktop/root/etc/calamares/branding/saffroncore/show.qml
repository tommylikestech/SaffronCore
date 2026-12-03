import QtQuick 2.0
import calamares.slideshow 1.0
Presentation {
    id: presentation
    Slide {
        Rectangle { anchors.fill: parent; color: "#1b1623" }
        Image { anchors.fill: parent; source: "welcome.png"; fillMode: Image.PreserveAspectCrop; opacity: 0.55 }
        Column {
            anchors.centerIn: parent
            width: parent.width * 0.78
            spacing: 18
            Text { text: "SaffronCore 2.1.0~alpha1\nInternal Alpha 1"; color: "#fff2e1"; font.pixelSize: 30; font.bold: true; width: parent.width; wrapMode: Text.WordWrap }
            Text { text: "A quieter desktop. Built on Debian."; color: "#f1c7a0"; font.pixelSize: 18; width: parent.width; wrapMode: Text.WordWrap }
            Text { text: "Installing alongside another OS? Its boot priority is preserved. If needed, select SaffronCore's shimx64.efi using your existing boot manager or the firmware file picker."; color: "#f3e3d6"; font.pixelSize: 15; width: parent.width; wrapMode: Text.WordWrap }
            Text { text: "Use at your own risk. Back up your files and review the partition plan before installing. Installation can cause data loss or boot failure. Provided without warranty; see the included risk notice."; color: "#f3e3d6"; font.pixelSize: 15; width: parent.width; wrapMode: Text.WordWrap }
        }
    }
}
