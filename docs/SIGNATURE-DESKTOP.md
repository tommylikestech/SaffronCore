# SaffronCore 1.1 · desktop guide

This build follows the interaction and visual direction of the supplied HarmonyOS photographs: a unified bottom shelf, a spacious app library, rounded colorful icons, desktop cards, and restrained glass. The artwork, icons and SaffronCore code are original. No Huawei branding, proprietary applications or HarmonyOS binaries are included.

Version **1.1** is offered in Testing. Debian package versions `1.2.12` and `1.2.12-1` are increasing build identifiers, so existing Version 1 installations upgrade correctly without reinstalling. The Version 1 ISO remains available for fresh installations.

## Everyday use

- The bottom taskbar combines favorites, running apps, workspaces and GNOME's real system controls. Drag pinned apps to reorder them; right-click to pin, unpin or move them. Keyboard users can press Menu or Shift+F10 on a focused icon. Home → Taskbar also provides a pinned-app list, move buttons and an app picker. Choose icon size, left/center alignment, a solid/translucent background and whether the search label appears. Click a focused single-window app to minimize it; repeated clicks cycle a multi-window app. Middle-click opens another window where supported. Scroll the app strip when it overflows. Multitasking retains this taskbar and hides GNOME's duplicate dash.
- Open the app library with its four-tile shelf icon or **Super+A**. Search installed applications, use Tab/arrow navigation, Page Up/Down for pages, Enter to launch, and Escape to close. Favorites appear first.
- **Super+K** opens Ask SaffronCore for local actions and browser searches. Only submitted web searches leave the device; text is not evaluated as a shell command.
- **Super+N** opens SaffronCore Notes. Notes and tasks save locally, with debounced atomic writes and visible save errors. Export or delete a note from the header; clear completed tasks from the Tasks page. Data lives in `~/.local/share/saffroncore/notes.json`, with file mode 0600. It is not cloud-synced or encrypted independently of your disk.
- Desktop clock, calendar and Focus widgets sit behind windows. Each has a × remove button; restore individual widgets or turn all of them off in Home → Widgets. Focus pauses notification banners for 25 minutes and restores the previous setting. Widgets hide in multitasking, while locked, and on small displays.
- The compact Productivity Bar supports media controls, Focus and running app activities. It stays visible on an empty desktop and hides over apps. Hover at the top edge to reveal it; it hides again after the pointer leaves. Super+B reveals and focuses it, Tab moves between controls and Escape hides it over an app. Home → Productivity Bar controls left/center/right position, smart hiding and whether it appears at all. It reserves no empty strip above maximized apps, and stays out of fullscreen apps and multitasking. See [the developer interface](PRODUCTIVITY-BAR.md).
- The sign-in and unlock prompts show a frosted clock and the selected account's real name (or username). GDM still owns password entry, retries, authentication and errors. A welcome appears only after successful authentication. The user list and “Not listed?” path remain available for shared computers.

## Updates and customization

Use System Update → Online updates → Testing, leave the token empty, and choose **Update SaffronCore & Debian packages**. After preparation, save work and restart to finish the desktop update. Accounts, personal files and preferences are retained; no partition is formatted. For the USB fallback, extract every file, run `bash INSTALL-USB.sh`, then choose **Restart & install**. No ISO boot is needed. USB remains recommended. OTA is experimental and uses the public signed `releases.txt`, with separate Testing and Stable channels; it never discovers releases through GitHub's API.

The existing first-session migration retains custom wallpaper, icon themes and favorites. Its previous values are recorded in `~/.local/state/saffroncore/signature-desktop.json`; installing 1.1 does not run a forced preference reset. **Home → Appearance → Restore default appearance** is an explicit reset of the theme, wallpaper and default favorites. Individual widgets, bar settings and taskbar preferences are saved in your account. Dash to Dock remains installed for people who return to the standard GNOME layout; do not enable both taskbars together.

Native GTK applications keep readable surfaces. Glass and motion have separate controls. SaffronCore adds no web runtime or resident Notes service; the bar reacts to D-Bus events, and the Focus timer only ticks while a focus is running. Clock/calendar cards refresh twice a minute. These are implementation choices, not a measured claim of faster CPU performance. Test measurements and their limits are in the verification record.

## Boot boundaries

The desktop update does not regenerate GRUB's menu, reinstall an EFI loader, change BootOrder, format a partition, or flash firmware. It retains the existing policy that prevents Debian GRUB updates from writing NVRAM or replacing another OS's fallback loader. Fresh ISO installation uses the previously tested Calamares boot policy; choosing an erase-disk installation still erases that selected disk.

Debian package maintenance is broader than the desktop update: a kernel/GRUB upgrade can legitimately regenerate boot files and menus. It is not an atomic filesystem rollback. Back up first. VM verification cannot certify physical Acer firmware or every possible dual-boot installation. Use the release at your own risk; see the included risk notice.
