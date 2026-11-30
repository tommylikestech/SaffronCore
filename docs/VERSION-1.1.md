# SaffronCore 1.1 — Testing

1.1 is an in-place desktop update from SaffronCore Version 1. It does not require an ISO, repartitioning or creating another account. Documents, photos, local Notes, account passwords, custom wallpaper and pinned-app preferences remain in place. Keep a backup of important files: the package update is not a full disk snapshot or a guarantee against power loss.

## Install over the air

1. Open **SaffronCore System Update → Online updates**.
2. Select **Testing**. Keep the configured `releases.txt` URL and **leave the token field empty**; the repository is public.
3. Choose **Update SaffronCore & Debian packages**, authenticate and wait for preparation to complete. Debian packages update during this step.
4. Save work, keep power connected and restart. SaffronCore installs the staged desktop package during startup, then returns to the normal login screen.

The product version is **1.1**; internal package versions are desktop **1.2.12** and updater **1.2.12-1**, so this is newer than the Version 1 internal builds. Testing never reaches Stable automatically. USB/local installation is the recommended fallback if the online host or network fails. Older Saffron-branded previews need the SaffronCore name-migration package once before using this feed.

## Changes

- A smaller Productivity Bar stays on the desktop, hides over apps and returns when the cursor reaches the top edge. Keyboard access is Super+B. Choose its position, keep it always visible, or turn it off.
- Remove clock, calendar and Focus widgets individually using their × buttons. Restore them from Home → Widgets; the master switch preserves your individual selection.
- Drag pinned taskbar apps to change their order. Right-click to pin, unpin or move apps. Home → Taskbar provides keyboard-friendly move buttons, an app picker, icon sizing, alignment, transparency and a search-label option.
- Multitasking has one taskbar. The large GNOME dash is hidden while the SaffronCore desktop is enabled and restored when it is disabled.
- Home uses direct labels and separate settings pages. Decorative slogans and the extra personalization card have been removed.

The Productivity Bar API remains version 1. No new kernel, firmware flasher or CPU-specific edition is included. Existing EFI paths, BootOrder and other OS loaders remain outside this desktop update. Debian package maintenance can update kernel/GRUB files under the existing no-NVRAM policy. The physical Acer Aspire 14 AI remains untested.

See the [completed verification and screenshots](VERIFICATION-1.1-CORE.md) for OTA data-preservation checks, desktop tests and current limitations.
