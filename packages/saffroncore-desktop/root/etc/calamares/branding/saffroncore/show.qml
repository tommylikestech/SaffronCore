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
            Text { text: "SaffronCore Version 1\nFirst Release"; color: "#fff2e1"; font.pixelSize: 30; font.bold: true; width: parent.width; wrapMode: Text.WordWrap }
            Text { text: "A quieter desktop. Built on Debian."; color: "#f1c7a0"; font.pixelSize: 18; width: parent.width; wrapMode: Text.WordWrap }
            Text { text: "USE AT YOUR OWN RISK. Experimental software may cause data loss, boot failure or device damage. Provided without warranty; contributors accept no liability to the extent permitted by law. Back up before installing."; color: "#f3e3d6"; font.pixelSize: 15; width: parent.width; wrapMode: Text.WordWrap }
        }
    }
}
