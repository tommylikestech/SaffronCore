SAFFRONCORE 1.1 — COMPLETE UPDATE AND REPAIR KIT

Use this on your installed SaffronCore 1.0 or 1.1 laptop.

1. Copy SaffronCore-1.1-Repair.zip to the laptop. This is a ZIP, not an ISO.
2. In Files, right-click the ZIP and choose Extract Here.
3. Open the extracted SaffronCore-1.1-Repair folder. You should see 9 files.
4. Right-click empty space inside that folder and choose Open in Console
   (or Open in Terminal, depending on the file manager).
5. Type this exact command, then press Enter:

     bash INSTALL.sh

6. Enter your laptop login password. No characters appear while typing it.
7. Wait for "Update complete". Save your work, log out, then sign back in.
   Press Super + K to open Compass, or launch SaffronCore Home.

Extract the entire ZIP first. Do not run files from inside Archive Manager.
Do not copy only INSTALL.sh. Keep all 9 files in the same folder.
Running with bash works even on a USB drive that disallows executable files.
Folder names containing spaces are supported. No fixed Downloads path is needed.

WHAT IS INCLUDED

INSTALL.sh                 The command you run; checks every file first.
install-saffroncore.sh          Installer and repair logic.
saffroncore-desktop_1.1.0_all.deb  ALL SaffronCore 1.1 desktop files and artwork.
CHECK.sh                   Compatibility and file check; no install or sudo.
DIAGNOSE.sh                Read-only troubleshooting report.
PACKAGE-FILES.txt          Full list of files inside the desktop package.
SHA256SUMS                 Checksums for all eight other files.
README.txt                 These instructions.
LICENSE                    SaffronCore source license.

The kit works offline on the standard Debian 13 / GNOME 48 SaffronCore install,
on 64-bit Intel or AMD. Debian/GNOME dependencies already belong to that
installation; this is not an offline replacement for the entire OS.

REPAIR BEHAVIOR

Reinstalls all packaged SaffronCore files, including missing system configuration;
can retry an interrupted SaffronCore install. Existing configuration edits and
personal settings are kept. A configuration backup goes in /var/backups/saffroncore/.
No disk formatting, forced logout or full Debian upgrade is performed.

IF IT STOPS

Read the exact error above "Update stopped". An installer log is saved in your
home folder as saffroncore-update-....log (root logs go in /var/tmp).
For a report from this same terminal, run:

  bash DIAGNOSE.sh

The report's saved path is printed. Send the error text and report contents
so the actual laptop problem can be diagnosed. A missing/damaged bundle file
means the ZIP needs extracting again; dependency or package-manager errors
need the specific error, not repeated attempts at the same command.

Optional: bash CHECK.sh checks the bundle and compatibility without installing.
