// Original SaffronCore sign-in UI. GPL-3.0-or-later, 2026.
// SDDM owns PAM, account/session models and login. Never log or persist credentials.
import QtQuick
import QtQuick.Controls.Basic
import QtQuick.Layouts

Rectangle {
    id: root
    color: "#101627"
    property bool busy: false
    property bool otherUser: userModel.count === 0
    property string feedback: ""
    property bool failed: false
    property date clockNow: new Date()
    property string loginName: otherUser ? userName.text.trim() : String(users.currentValue || "")
    property string displayName: otherUser ? userName.text.trim() : (users.currentText || String(users.currentValue || ""))
    property string powerAction: ""

    function submit() {
        if (busy || loginName.length === 0 || sessions.currentIndex < 0) return;
        busy = true;
        failed = false;
        feedback = qsTr("Signing in…");
        sddm.login(loginName, password.text, sessions.currentIndex);
        password.clear();
    }
    function chooseAccount() {
        password.clear();
        feedback = "";
        failed = false;
        if (otherUser) userName.forceActiveFocus();
        else password.forceActiveFocus();
    }

    Image {
        anchors.fill: parent
        source: config.background || "/usr/share/backgrounds/saffroncore/orbit.svg"
        sourceSize.width: 2560
        sourceSize.height: 1440
        fillMode: Image.PreserveAspectCrop
        asynchronous: true
    }
    Rectangle { anchors.fill: parent; color: "#66060a15" }
    // Minute-aligned clock; no idle frame loop and no mandatory animation.
    Timer {
        id: clockTimer
        interval: 60000 - (Date.now() % 60000)
        repeat: false
        running: true
        onTriggered: { root.clockNow = new Date(); interval = 60000 - (Date.now() % 60000); start(); }
    }
    Connections {
        target: sddm
        function onLoginFailed() {
            root.busy = false;
            root.failed = true;
            root.feedback = qsTr("Couldn’t sign in. Check your username and password.");
            password.clear();
            password.forceActiveFocus();
        }
        function onLoginSucceeded() {
            password.clear();
            root.feedback = root.displayName ? qsTr("Welcome, %1").arg(root.displayName) : qsTr("Welcome");
        }
        function onInformationMessage(message) {
            root.feedback = String(message).slice(0, 512);
        }
    }

    Item {
        width: 460
        height: 550
        anchors.centerIn: parent
        anchors.verticalCenterOffset: -26
        scale: Math.min(1, (root.width - 32) / width, (root.height - 128) / height)
        Image {
            source: "/usr/share/icons/hicolor/scalable/apps/saffroncore.svg"
            sourceSize.width: 64; sourceSize.height: 64
            width: 56; height: 56
            anchors.horizontalCenter: parent.horizontalCenter
            y: 4
        }
        Text {
            y: 72; width: parent.width
            text: "SaffronCore"; textFormat: Text.PlainText; renderType: Text.NativeRendering
            font.family: "Inter"; font.pixelSize: 14
            color: "#d9d7df"; horizontalAlignment: Text.AlignHCenter
        }
        Rectangle {
            x: 47; y: 112; width: 366; height: 146; radius: 28
            border.color: "#40ffffff"
            gradient: Gradient {
                GradientStop { position: 0; color: "#30e8ebff" }
                GradientStop { position: 1; color: "#16a7b3d9" }
            }
            Text {
                y: 9; width: parent.width
                text: Qt.formatTime(root.clockNow, Qt.locale().timeFormat(Locale.ShortFormat))
                textFormat: Text.PlainText; renderType: Text.NativeRendering
                font.family: "Inter"; font.pixelSize: 58; font.weight: Font.Light
                color: "#f8f7fc"; horizontalAlignment: Text.AlignHCenter
            }
            Text {
                y: 108; width: parent.width
                text: Qt.formatDate(root.clockNow, "dddd, MMMM d")
                textFormat: Text.PlainText; renderType: Text.NativeRendering
                font.family: "Inter"; font.pixelSize: 14
                color: "#e1e2ee"; horizontalAlignment: Text.AlignHCenter
            }
        }
        Text {
            y: 286; width: parent.width
            text: root.displayName ? qsTr("Hello, %1").arg(root.displayName) : qsTr("Welcome to SaffronCore")
            textFormat: Text.PlainText; renderType: Text.NativeRendering
            font.family: "Inter"; font.pixelSize: 24; font.weight: Font.Medium
            color: "#fff4e6"; horizontalAlignment: Text.AlignHCenter
            elide: Text.ElideRight
        }
        Choice {
            id: users
            x: 64; y: 327; width: 332
            model: userModel; textRole: "realName"; valueRole: "name"
            displayText: currentText || String(currentValue || "")
            currentIndex: Math.max(0, userModel.lastIndex)
            visible: !root.otherUser && userModel.count > 1
            enabled: !root.busy
            Accessible.name: qsTr("Account")
            onActivated: root.chooseAccount()
        }
        TextField {
            id: userName
            renderType: Text.NativeRendering
            // A steady caret keeps focus clear without continuous idle redraws.
            cursorDelegate: Rectangle { width: 2; color: "#efbb94"; visible: parent.activeFocus }
            x: 64; y: 327; width: 332; height: 44
            visible: root.otherUser
            enabled: !root.busy
            placeholderText: qsTr("Username")
            maximumLength: 256
            font.family: "Inter"; font.pixelSize: 16
            color: "#fff4e6"; placeholderTextColor: "#b5becf"
            leftPadding: 16
            inputMethodHints: Qt.ImhNoPredictiveText | Qt.ImhNoAutoUppercase
            Accessible.name: qsTr("Username")
            background: Rectangle { radius: 14; color: "#e6172034"; border.color: parent.activeFocus ? "#efbb94" : "#56627b" }
            onAccepted: password.forceActiveFocus()
        }
        Text {
            y: 337; width: parent.width
            visible: !root.otherUser && userModel.count <= 1
            text: qsTr("Your space is ready."); textFormat: Text.PlainText; renderType: Text.NativeRendering
            font.family: "Inter"; font.pixelSize: 14
            color: "#c7ccdd"; horizontalAlignment: Text.AlignHCenter
        }
        TextField {
            id: password
            renderType: Text.NativeRendering
            cursorDelegate: Rectangle { width: 2; color: "#efbb94"; visible: parent.activeFocus }
            x: 64; y: 389; width: 276; height: 50
            enabled: !root.busy
            placeholderText: qsTr("Password")
            echoMode: TextInput.Password
            maximumLength: 4096
            inputMethodHints: Qt.ImhSensitiveData | Qt.ImhNoPredictiveText | Qt.ImhNoAutoUppercase
            selectByMouse: false
            font.family: "Inter"; font.pixelSize: 16
            color: "#fff4e6"; placeholderTextColor: "#c7ccdd"
            leftPadding: 18
            Accessible.name: qsTr("Password")
            background: Rectangle {
                radius: 16; color: "#e6172034"
                border.width: password.activeFocus ? 2 : 1
                border.color: root.failed ? "#ff8a7c" : password.activeFocus ? "#efbb94" : "#56627b"
            }
            onAccepted: root.submit()
        }
        ActionButton {
            x: 350; y: 389; width: 46; height: 50
            text: "→"; font.pixelSize: 24; prominent: true
            enabled: !root.busy && root.loginName.length > 0 && sessions.currentIndex >= 0
            Accessible.name: qsTr("Sign in")
            onClicked: root.submit()
        }
        Text {
            x: 28; y: 454; width: 404; height: 38
            text: root.feedback || (sessions.count === 0 ? qsTr("No desktop sessions are installed.")
                  : keyboard.enabled && keyboard.capsLock ? qsTr("Caps Lock is on") : qsTr("Enter your password to sign in"))
            textFormat: Text.PlainText; renderType: Text.NativeRendering
            font.family: "Inter"; font.pixelSize: 13
            color: root.failed ? "#ffaca1" : "#dccabb"
            horizontalAlignment: Text.AlignHCenter; wrapMode: Text.WordWrap
            Accessible.role: Accessible.StaticText
            Accessible.name: text
        }
        ActionButton {
            anchors.horizontalCenter: parent.horizontalCenter
            y: 500; height: 36
            text: root.otherUser ? qsTr("Choose an account") : qsTr("Use another account")
            visible: userModel.count > 0
            enabled: !root.busy
            onClicked: { root.otherUser = !root.otherUser; root.chooseAccount(); }
        }
    }

    RowLayout {
        anchors.left: parent.left; anchors.bottom: parent.bottom; anchors.margins: 24
        spacing: 10
        Choice {
            id: sessions
            Layout.preferredWidth: Math.min(350, root.width - 160)
            model: sessionModel; textRole: "name"; valueRole: "file"
            currentIndex: sessionModel.lastIndex
            enabled: !root.busy
            Accessible.name: qsTr("Desktop session")
        }
        Choice {
            visible: keyboard.enabled && keyboard.layouts.length > 1 && root.width > 740
            Layout.preferredWidth: 170
            model: keyboard.layouts; textRole: "longName"
            currentIndex: keyboard.currentLayout
            enabled: !root.busy
            Accessible.name: qsTr("Keyboard layout")
            onActivated: keyboard.currentLayout = currentIndex
        }
    }
    ActionButton {
        anchors.right: parent.right; anchors.bottom: parent.bottom; anchors.margins: 24
        text: qsTr("Power")
        enabled: !root.busy && (sddm.canPowerOff || sddm.canReboot)
        onClicked: powerDialog.open()
    }
    Dialog {
        id: powerDialog
        anchors.centerIn: parent
        width: Math.min(400, root.width - 40)
        modal: true
        title: qsTr("Power options")
        closePolicy: Popup.CloseOnEscape | Popup.CloseOnPressOutside
        background: Rectangle { radius: 24; color: "#20293e"; border.color: "#56627b" }
        header: Label { text: powerDialog.title; color: "#fff4e6"; font.family: "Inter"; font.pixelSize: 20; padding: 24 }
        contentItem: ColumnLayout {
            spacing: 12
            Label { text: qsTr("Choose what happens next."); color: "#c7ccdd"; font.family: "Inter"; wrapMode: Text.WordWrap }
            ActionButton { text: qsTr("Restart"); visible: sddm.canReboot; Layout.fillWidth: true; onClicked: { root.powerAction = "restart"; powerDialog.close(); confirmPower.open(); } }
            ActionButton { text: qsTr("Shut down"); visible: sddm.canPowerOff; Layout.fillWidth: true; onClicked: { root.powerAction = "shutdown"; powerDialog.close(); confirmPower.open(); } }
            ActionButton { text: qsTr("Cancel"); Layout.fillWidth: true; onClicked: powerDialog.close() }
        }
    }
    Dialog {
        id: confirmPower
        anchors.centerIn: parent
        width: Math.min(400, root.width - 40)
        modal: true
        closePolicy: Popup.CloseOnEscape
        background: Rectangle { radius: 24; color: "#20293e"; border.color: "#56627b" }
        contentItem: ColumnLayout {
            spacing: 16
            Label { text: root.powerAction === "restart" ? qsTr("Restart this device?") : qsTr("Shut down this device?"); color: "#fff4e6"; font.family: "Inter"; font.pixelSize: 20; wrapMode: Text.WordWrap; Layout.fillWidth: true }
            Label { text: qsTr("Other signed-in users may have unsaved work."); color: "#c7ccdd"; font.family: "Inter"; wrapMode: Text.WordWrap; Layout.fillWidth: true }
            ActionButton { text: qsTr("Cancel"); Layout.fillWidth: true; onClicked: confirmPower.close() }
            ActionButton { text: root.powerAction === "restart" ? qsTr("Restart") : qsTr("Shut down"); prominent: true; Layout.fillWidth: true; onClicked: { confirmPower.close(); if (root.powerAction === "restart") sddm.reboot(); else sddm.powerOff(); } }
        }
    }
    Component.onCompleted: {
        // On first use prefer the native session; respect a remembered choice afterward.
        if (!userModel.lastUser) {
            for (var i = 0; i < sessions.count; ++i) {
                if (String(sessions.valueAt(i)).indexOf("saffroncore-native") >= 0) { sessions.currentIndex = i; break; }
            }
        }
        if (sessions.currentIndex < 0 && sessions.count > 0) sessions.currentIndex = 0;
        root.chooseAccount();
    }
}
