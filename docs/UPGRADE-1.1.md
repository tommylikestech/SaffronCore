# Moving from SaffronCore 1.0 to 1.1

You can update from the running SaffronCore desktop. No ISO, USB boot or reinstallation is needed.

For the new **restart-based installer**, use `out/recovery/saffroncore-recovery-update_1.1.0-1_all.deb`. It installs the native **SaffronCore System Update** app and the complete payload. The app prepares a one-time internal-drive update boot, installs before the desktop starts, then restarts normally. See [the restart instructions](recovery/START-HERE.txt) and [password recovery](recovery/LOGIN-RECOVERY.txt). The ZIP procedure below is the earlier in-session alternative.

Copy **`out/updates/SaffronCore-1.1-Repair.zip`** to your SaffronCore laptop. In Files, right-click it and choose **Extract Here**. Open the extracted **SaffronCore-1.1-Repair** folder (nine files), right-click empty space and choose **Open in Console** (or **Open in Terminal**). Run:

```sh
bash INSTALL.sh
```

Enter your login password when asked. When it says **Update complete**, save your work, **log out and sign back in**. Press **Super + K** for Compass, or open SaffronCore Home. A restart also loads the new desktop, but the updater never forces one.

Keep all nine files together and extract the archive before running it. The launcher checks every included file. It works without executable permissions and from folders with spaces, including USB storage. It reinstalls all SaffronCore desktop 1.1.0 files, restores missing SaffronCore system configuration, and can retry an interrupted SaffronCore package installation. Existing configuration edits and personal preferences are retained.

The kit works offline on the standard 1.0/1.1 installation. It is for installed, 64-bit Intel/AMD SaffronCore systems using Debian 13 and GNOME 48; it does not convert another distro or downgrade a newer SaffronCore version. It includes all SaffronCore desktop files; Debian/GNOME dependencies are supplied by the existing OS, not by this small archive.

To check compatibility first without installing or asking for administrator access:

```sh
bash CHECK.sh
```

The updater verifies its embedded package, checks dependencies, backs up SaffronCore's system configuration under `/var/backups/saffroncore/`, and saves an installation log there. Personal desktop preferences are kept. Unmodified system defaults are updated; files you edited are retained, with the new defaults available as `.dpkg-dist` where applicable. The backup contains configuration, not a complete system snapshot.

If Software is busy, APT can wait for it to finish. Installer logs are saved from preflight onward in your home folder as `saffroncore-update-*.log`; the privileged stage also logs to `/var/tmp` and its configuration backup directory. Keep the exact error text if it stops. From the extracted folder, run `bash DIAGNOSE.sh` for a read-only report of package states, missing files, desktop extensions and disk space. The report's path is printed. This helps distinguish a damaged copy from a package-manager or desktop-session problem.

Existing personal GNOME preferences can override the new defaults; Compass remains available through Super + K and the panel. The updater does not reset personal preferences.

This updates SaffronCore's own desktop components. Normal Debian security/application updates remain available in **Compass → Software & updates**.

The direct package method is also available:

```sh
sudo apt install ./saffroncore-desktop_1.1.0_all.deb
```

The repair kit additionally performs compatibility and integrity checks, saves a configuration backup, restores missing configuration, preserves edited system configuration without prompting, and updates `/etc/saffroncore-release`.

The single-file form is still available as `out/updates/saffroncore-update-1.1.run`. Run it with `bash /path/to/saffroncore-update-1.1.run --repair`. Both forms are generated from the same installer template. Prefer the ZIP when you want visible package files and the diagnostic tool.

The original 1.0 ISO and desktop package remain in `out/`. Version 1.1's ISO/package are in `out/1.1/`; the repair ZIP, extracted folder, standalone updater and checksums are in `out/updates/`.
