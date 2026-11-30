# SaffronCore 1.3.0 — Testing

**Withdrawn:** all uploaded v1.3.0 release files have been removed. This page retains the historical release description. Use [1.3.1](VERSION-1.3.1.md) for current downloads and upgrade instructions. [Removed files and contents](REMOVED-1.3.0-FILES.md).

1.3.0 is an in-place desktop update. It keeps your account, documents, photos, Notes, custom wallpaper and desktop preferences. Home is added to the end of your pinned apps once; you can move or unpin it afterward. Back up important files before testing. This is a package update, not a disk snapshot.

## What changed

- **Home is the customization app**, pinned by default. Its first page links directly to Appearance, Taskbar, Widgets and Productivity Bar. New options include accent color, 12/24-hour clocks, taskbar date and weekday, calendar week numbers, left/right widgets, Focus duration, menu effects, and file/web search switches.
- **System updates and Package updates have separate tabs.** Check first. Installation controls appear only when the check finds something available. A SaffronCore update is prepared before you explicitly choose **Restart & install**. Package updates never restart automatically.
- **Ask SaffronCore** opens a small window with **Super+K**. Search apps, filename matches in your home folders, and settings. Choose Web or press **Alt+Enter** for inline Bing results; selecting a result opens your browser. Nothing is sent online while typing local queries. There is no AI account, background web engine or shell execution.
- **Click the playing track** in the compact Productivity Bar to expand previous, pause/resume and next controls. Availability depends on the media app's MPRIS support. The bar keeps its desktop visibility and top-edge reveal behavior.
- **Control center and calendar** use coordinated SaffronCore surfaces and a shortcut to Home. Native GNOME controls remain in place. Menu transparency can be turned off.

## Update from an older SaffronCore release

In the **old updater**, open **Online updates**, choose **Testing**, leave the token empty, and choose **Update SaffronCore & Debian packages**. That older button updates Debian packages too. When preparation finishes, save work and restart. The new two-tab updater arrives with 1.3.0.

In the **new updater**, open **System updates → Check for updates → Download & prepare**. Authenticate, wait for preparation, then choose **Restart & install** when ready. If there is no newer release, no install/restart button is offered. **Package updates → Check package updates** refreshes APT lists and displays available upgrades; choose **Install package updates** separately.

Checks use the signed HTTPS `releases.txt`, not GitHub's API. Testing stays separate from Stable. Hosting and network limits still apply. [Update details](PRIVATE-OTA.md).

## USB fallback — recommended

Download `SaffronCore-1.3.0-USB.zip`, extract all its files, and run `bash INSTALL-USB.sh` on your installed SaffronCore system. Then open **System Update → System updates → Check for updates → Prepare update → Restart & install**. The USB carries an ordinary package; you never boot from it. The complete desktop payload is included. A failed online check does not prevent a verified, newer local payload being offered.

Legacy installations still named Saffron need this local package once for the name migration. [Complete instructions](recovery/START-HERE.txt).

## Version and limits

The product, desktop package and updater now all use **1.3.0**, from the repository's `VERSION` file. Future maintenance releases use **1.3.1**, **1.3.2**, and so on. 1.3.0 was selected because earlier internal builds had already reached 1.2.12; going back to 1.2.1 would be a downgrade. Historical downloads retain their original names and versions.

No new ISO, Debian major upgrade, CPU-specific edition or firmware image is included. The existing Version 1 ISO remains the fresh-install image. Desktop updates preserve EFI files and boot order; Debian package maintenance can update kernel/boot files under the existing no-NVRAM policy. Physical Acer firmware remains untested. Use at your own risk, without warranty; see [RISK-NOTICE.txt](../RISK-NOTICE.txt).

See [verification](VERIFICATION-1.3.0.md) and [screenshots](SCREENSHOTS.md).
