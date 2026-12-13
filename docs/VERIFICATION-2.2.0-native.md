# Native 2.2 development verification

> Historical alpha record. See the [2.2 Beta 1 update and verification](VERIFICATION-2.2.0-beta1.md) for the current migration, source coverage and release limits.

Dates: 4, 6, 8, 9 and 12 December 2026, America/Chicago. Local branch `codex/native-desktop-2.2`.
Current development packages: `2.2.0~alpha25`. GNOME-free removal, reboot,
password login, signed in-place native updates and a fresh ISO installation pass in the VM. This is
not a public release. Published 2.1 and both update feeds remain unchanged.
Historical verification does not certify a later artifact or physical device.
The December 4 and December 6 feature tests below used the evolving alpha1
packages. The alpha2 and alpha3 checkpoints and artifact checks are recorded separately.

## Environment and evidence

### Alpha25 final native ISO and fresh installation — December 12

Final local ISO: `SaffronCore-2.2.0-alpha25-native-amd64.iso`, 1,777,008,640 bytes,
SHA256 `987b87e11937dc675b508c91204e6df6233f7a2eaeb15eba1556596d5aa3fdf9`.
Its root squashfs SHA256 is
`015b3d7ce9712fd6fc11e5abe8b7923fb9d557eb484d4f261cc3bbc3aaaedbb1`.
Package source remains `134e7322852e4692e5fdb391c3f3f7117491f17d`; image session
configuration is `b33d481a51681dab96576fdc226212d16659fba7`. The later media-label
fix in `f2128e5060a78db22f7c7e68c7a6549237a34d7a` only changes the outer
`SAFFRONCORE.txt` description and its checksum. The initial ISO is archived under
`candidate-history/alpha25-first-image`; it is not the final download. The media
rebuild compared every payload file and retained the boot setup with xorriso
boot replay. Final root bytes and all twelve native packages stayed identical.

The final ISO was extracted again and passed the explicit development image
audit: 1,412 packages, exact native/Home runtime hashes, clean package database,
no GNOME desktop/GDM/store or unintended alternative desktop, both CPU vendors'
microcode, expected branding/boot configuration, empty home directories and
machine IDs, locked shipped accounts, and no private credentials detected in
879 scanned configuration files. **Public corresponding-source coverage remains
incomplete for 75 binary versions.** The default strict audit fails on that
gap; `--development` records it without waiving publication requirements.
Evidence: `native-alpha25-image-audit.*`, `native-alpha25-source-publication-gate.txt`
and `native-alpha25-media-notice-provenance.json`.

Final-image runtime tests used separate disposable QEMU/KVM machines, four vCPUs,
6 GiB RAM, VirtIO software graphics at 1280×800 and virtual HDA audio:

- UEFI Secure Boot live login reached SaffronCore Native. All mounted-media
  checksums, twelve installed package identities/runtime hashes, native-only
  compositor/protocol checks, real network/audio/power discovery and thirteen
  Home pages passed. Flathub was configured; no system units had failed.
- A separate legacy BIOS machine booted the same final ISO into the visible
  native desktop and passed the native-only smoke check. This was a live boot,
  not a legacy BIOS disk installation.
- Home's actual Install button launched Calamares. Its real UI rejected a
  three-character password and accepted four characters. Automatic login stayed
  unchecked. Installation to a new blank 40 GiB disk completed all jobs,
  including the signed bootloader and native finalization. The complete session
  log reports `completion: succeeded`.
- After normal live shutdown, the installed disk booted without the ISO. The
  branded SDDM greeter required authentication: a wrong password started no user
  desktop, and the correct password opened the native session. All twelve exact
  package/runtime checks, Home's thirteen pages and native services passed again.
  The installed root is ext4; the temporary live account/installer were removed,
  root is locked, no passwordless sudo rule remains, and Debian security/update
  sources are present. Secure Boot and integrity lockdown remained enabled.
- Installer before/after hashes of Boot variables match. The new empty fallback
  directory received the signed boot chain; there were no unrelated EFI files
  on this blank disk. This does not establish coexistence with another OS.
- The visible App Library and Control Center opened. Desktop hardware correctly
  has no Shelf battery icon. The branded native PAM lock covered the desktop,
  rejected the wrong password and returned to the session after the correct one.

Evidence: `native-alpha25-fresh/` and `native-alpha25-bios/`. The kernel is
`6.12.121+deb13-amd64`. Initial boot probes ran before SDDM/Shelf readiness; the
smoke check now waits up to thirty seconds for the real Shelf. One cold Home
preview exceeded the QA test's arbitrary 700 ms delay; the real preview rendered,
and QA now waits for the actual bounded preview job, up to five seconds. Those
test-harness corrections did not change the frozen runtime. An initial log
assertion looked for the wrong completion wording; the saved Calamares log and
completed installer UI establish the actual successful result.

The separate native package archive contains twelve exact native/shared debs,
excluding the optional GNOME adapter. SHA256:
`d352a7ea1181f5f2d347448061967cc8b7cdc2a9d0353c9887cc786afbdf6326`.
Every archive member, checksum and delivered guide was reopened and verified.
The USB bundle below updates the installed profile; it does not silently migrate
a GNOME installation or change display managers. Public feeds and 2.1 remain
unchanged. Physical Acer, encrypted/dual-boot installation, deep suspend,
accessibility and complete settings/feature parity remain separate gates.

After the fresh-install checks, three ten-second idle samples reported user
process PSS of 618.70–624.88 MiB, whole-guest memory used excluding available
memory of 918.50–925.15 MiB, and user-process CPU of 0.0–0.1% of one core.
This is a quiet software-rendered VM sample, not a matched GNOME comparison,
minimum-memory requirement or physical battery/frame-time claim. Normal
installed-system poweroff completed in 1.106 seconds in this run. Neither short
sample establishes that the historical intermittent shutdown delay is fixed.
Evidence: `native-alpha25-fresh/installed-idle.json` and
`native-alpha25-fresh/installed-shutdown.json`.

### Alpha25 fresh dependency resolution and signed update — December 12

Frozen package source: `134e7322852e4692e5fdb391c3f3f7117491f17d`.
Thirteen packages were built and inspected; twelve are installed in the native
VM. The updater is 5,323,722 bytes with SHA256
`e8e06e28b4a4cf10f54f1fdd21a12758c3d665d426d473d1f8b144e0805e11f7`.
The USB ZIP has nine files and SHA256
`44face099b0aea8ae46d5dbbc496d8fec4f73a083d5bdd0bb7b34981dd3008af`.
All member checksums, delivered instructions and exact nested updater bytes
were checked (`native-alpha25-usb-inspection.json`).

The fresh alpha24 image exposed a dependency hidden by the upgraded VM: SDDM's
recommended default theme selected Breeze and pulled in Plasma. That build was
rejected by the image hook, not accepted as a native candidate. Alpha25 declares
`Provides: sddm-theme` for SaffronCore's existing theme. The real Debian resolver,
with an empty installed-package database and recommendations enabled, then
selected the native packages without GNOME, Plasma or either software store
(`native-alpha25-fresh-resolution.txt`). This is a resolver result; the separate
image boot and installation results must establish runtime acceptance.

An actual alpha24-to-alpha25 update used Home's real callbacks, the frozen
updater, and a signed ordinary HTTPS text feed inside the disposable VM.
Preparation authenticated, staged the update, and left restart as an explicit
choice. Restart authenticated again, ran the systemd offline installation and
returned to the native greeter. Early probes observed the restart transition and
running install; the final state was complete. Password login passed. All twelve
package identities and runtime hashes matched, dpkg was clean, and GNOME remained
uninstalled. Existing files, Notes, password hashes, preferences, network profiles,
service configuration, EFI files and Boot variables matched their baseline.
Secure Boot and integrity lockdown stayed enabled. The updater restored its
production verification key; disposable TLS trust and signing keys were removed.
Evidence: `native-alpha25-ota/`. Nothing was published.

On those installed bytes, Home's thirteen pages, missing-pin handling and actual
legacy/native pin migration passed. Focused update-state tests also passed; the
real signed update above is separate from those controlled UI tests. The native
smoke test now accepts an explicit native-only mode and verified compositor
surfaces, security plugin, portals' required Wayland protocols and private IPC
without a GNOME session entry. Real service discovery found wired networking,
PipeWire and power profiles. A kernel/ACPI/UPower laptop fixture reported 55%; its
icon remained present with the percentage off and on. One normal poweroff took
1.597 seconds; this does not establish that the historical intermittent portal
teardown delay is fixed. Physical laptop results and broader alpha24 workflows
remain separately scoped evidence.

Image recipe commit `b33d481a51681dab96576fdc226212d16659fba7` additionally selects
the native Wayland session in live-config and Calamares. It changes image
configuration, not the frozen alpha25 package bytes. The final image and fresh
installation results are recorded above. Public source coverage must be extended
for its current Debian dependencies before any public distribution; passing a
development content audit does not waive that gate.

### Alpha23/24 GNOME retirement and signed native update — December 12

Alpha24 package source is `93b6e3fdbeadc7d53d926d5072ce73a88d5e86f9`.
Thirteen packages were rebuilt; a native-only installation uses twelve, excluding
the optional GNOME adapter. SHA256 lists and source-file/nested-package comparisons
are in `artifacts/2.2.0~alpha24/SHA256SUMS` and
`evidence/artifact-inspection-2.2.0~alpha24.json`. The updater is 5,323,476 bytes,
SHA256 `6292b9a833ed59d1ceb2e06e5c82484e8c23f3aa2dbcfd21de532cea4af476ab`.
No QA extension, signing private key or password was embedded. Old alpha22 bytes
remain frozen. The initial twelve-package alpha23 candidate is archived in
`candidate-history/alpha23-initial-split`; a later thirteen-package alpha23 set
added the native profile, full account management and bounded greeter recovery.

The shared core owns preferences/artwork, the shell package owns shared Ask and
media code, and Home no longer requires GNOME Control Center. The separate
`saffroncore-gnome-session` owns GNOME dependencies, extension and defaults.
Versioned file ownership transferred in a real alpha22-to-alpha23 APT upgrade.
After explicitly selecting the packaged SDDM profile, an inspected APT removal
actually uninstalled GNOME Shell, Control Center, GDM, session, settings daemon,
Software and extensions. It retained the native desktop/Home and useful shared
libraries, applications, keyring and hardware services. Configuration-only
records were retained intentionally. A normal reboot and existing-password
native login succeeded (`native-alpha23-transition/`).

Native Home Users uses AccountsService and polkit. Actual UI paths created a
standard QA account, logged it into the native session with a four-character
password, cancelled and completed promotion, demoted it, cancelled and completed
sign-in locking, unlocked it, renamed it and removed it while retaining its
home-file contents/mode/owner. Only that disposable account/file was then cleaned
up. The original users/password hashes and data fixtures passed again. Evidence:
`native-alpha23-transition/users-*.png`, `native-alpha23-users-*.png` and
`user-file-cleanup.txt`. This does not certify domain accounts or every PAM setup.

Removing Software exposed a real Home Taskbar crash: PyGObject raises TypeError
for a missing desktop entry. Alpha24 uses a bounded shared lookup and preserves
missing saved pins. Actual installed GTK navigation now builds all thirteen Home
pages. Real GSettings/dconf checks cover missing GNOME schema, one-time migration,
explicit empty/native pins and preserving the old values.

The real Home update callbacks read a signed ordinary HTTPS text feed hosted only
inside QEMU. A disposable Ed25519 key and TLS trust were confined to that VM.
The frozen updater bytes were downloaded and verified; cancelling polkit left
the desktop unchanged. Download & prepare installed the new updater and staged
the native components. Cancel removed the restart trigger and hid install/restart
actions. Checking again found the already-verified local payload; the test feed
then failed signature verification because installation had correctly restored
the production public key. The local update still prepared successfully.
Explicit Restart & install authenticated and ran the real systemd offline boot,
updated the twelve installed packages and rebooted into the SaffronCore greeter.
The first QA status probe ran during boot before completion and was premature;
the final record is `complete`, not that transient observation.

After password login, package/runtime hashes matched the tested artifacts and
dpkg was clean. GNOME stayed absent. Personal fixtures, Notes, account/password
hashes, desktop preferences, network profile hashes and persistent service policy
matched their baseline. Every EFI file and Boot variable hash matched; Secure
Boot and integrity lockdown remained enabled. The real public signed-feed check
subsequently reported no newer update and exposed no install/restart button.
Disposable keys, TLS trust and failure configuration were removed. Evidence:
`native-alpha24-ota/`. This is a signed local-fixture OTA test, not publication.

Visible alpha24 checks also covered App Library paging/search/dismissal, Notes,
Spaces, Control Center volume/mute against the real audio service, and its Home
network route. Super+K opened native Sound, Wi-Fi, Bluetooth, Displays, Keyboard,
Power, Date/time and Users; screenshots were inspected. Adapter absence and the
VM's unavailable NTP service were shown rather than fabricated hardware state.
Notification actions reached their real sender, dismissal/history/scroll worked,
and locking hid the desktop; incorrect passwords failed and the existing PAM
password unlocked it. A battery-free desktop hid its icon; actual UPower loss
and recovery preserved the preference and correct visibility. Earlier laptop
fixture results are historical unless repeated against this set.

A real Flatpak editor with a persistent no-host-filesystem override could not
read the QA file directly. The native portal chooser granted it, the editor
displayed its content and saved the edit. The initial automated Enter did not
finish selection; clicking Open did. The assertion was also corrected to use
the exported document basename rather than a host path. Only the QA file/grant
was removed and previous permissions restored. Evidence: `native-alpha24-flatpak/`.
These tests retain GTK applications; removing GNOME desktop components does not
mean removing GTK or applications merely because their ID starts with GNOME.

Alpha23 actual greeter/compositor kills recovered in about 2.56 seconds, followed
by wrong/correct password checks. Alpha24 real headless child-process tests again
passed normal/failed launch, abnormal/clean unexpected exit and the three-failure
budget. A permanently failing compositor stopped retries in both versions and
repair/restart restored the greeter. Normal Ctrl+Alt+F3 displayed a working login
console, but after permanent greeter failure the VirtIO framebuffer remained
black despite a running getty, active text-mode VT and console contents. Stopping
SDDM, repainting and setupcon did not fix that display; graphical restart did.
Visible terminal recovery under that fault remains unaccepted, as does the exact
SDDM-version maintenance policy. No broad graphics or firmware fix is claimed.

The development USB ZIP contains the exact tested updater and nine total files;
all eight member checksums and the delivered instructions were checked. Its
SHA256 is `93d4dbd3989a49ecd98eb624ec1d97a5fd4a5708d1fee200c808636e27261ee5`.
Alpha packaging requires an explicit development flag. This bundle updates the
installed profile; it does not silently switch login managers or remove GNOME
from another installation. A fresh native image build using these same package
bytes is in progress; image boot/fresh installation is not yet accepted.

Earlier alpha22 follow-up found the slow shutdown waiting roughly ninety seconds
for xdg-document-portal/FUSE teardown. A subsequent poweroff completed in 2.102
seconds without force; that does not prove the intermittent issue fixed. Qt live
appearance, accessibility/advanced settings, physical gesture/battery/multi-monitor
coverage and the shared VM deep-suspend failure remain separate open limits.

### Alpha22 package rebuild and settings routes — December 12

The final eleven-package set corresponds to source
`7c1d8d6a007a800685c215944d20594ffe6cc65c`. Package manifest SHA256:
`489a239c713aff141b1d29a7f3414ecb2ba6b591949977bab5c9fd3293cc8993`.
Alpha21 packages and their prior evidence remain unchanged. No public feed,
GitHub publication, signed native OTA or ISO was produced.

Ask's device-setting results now call Home's validated `--device-panel` entry
point instead of GNOME Control Center directly. Nested `system/datetime` and
`system/users` targets are preserved. Native Users opens existing password and
standard-account actions with a persistent explanation of the remaining full
user-management limitation. Other unsupported native panels show an explanatory
dialog; they do not silently launch an incompatible process. GNOME fallback
behavior remains available.

All eleven packages were rebuilt to keep exact version dependencies aligned.
The actual alpha21-to-initial-alpha22 APT upgrade ran while locked, preserved the
compositor and locker PIDs, and retained the mapped alpha21 locker bytes until
normal PAM authentication. Installed package/runtime identities, personal test
files, existing Notes, accounts/password hashes, preferences, network profiles,
service configuration and EFI/Boot variables passed preservation checks.

Actual native Super+K query/result activation opened all eight intended Home
destinations: Sound, Wi-Fi, Bluetooth, Displays, Keyboard, Power, Date & time and
Users. Both account dialogs opened and closed without changes. The unsupported
Printers dialog explained the limitation and Escape dismissed it. In an actual
GNOME login, all eight Ask actions opened their real fallback panels, including
Date & Time and Users subpages. GNOME Settings navigation/window preferences
were restored exactly. Wi-Fi/Bluetooth adapter absence was visible in this VM;
these route checks do not repeat physical connection or pairing coverage.

The first automated Ask launch used a transient systemd unit with its default
main-process lifetime. Closing Ask killed its child Home process. This was a QA
harness error, not the normal shell launch path. Native tests then used actual
Super+K and keyboard activation. GNOME tests used an actual Ask window in a unit
with `ExitType=cgroup`; the QA fallback session did not bind Super+K, so that
fallback shortcut is not claimed as passing. Screenshots and journals preserve
these distinctions. Existing search regression tests also passed.

### Alpha22 Bluetooth startup correction and final bytes — December 12

The route tests exposed another real issue: with no Bluetooth kernel adapter,
the hardware-conditioned BlueZ service did not acquire its D-Bus name, leaving
the page showing its initial loading message beyond six seconds. The corrected
native package adds one initial five-second timer, cancels it on owner discovery,
loss or cleanup, and keeps the existing name watch for later recovery. It changes
neither pairing credentials nor radio permissions.

The first candidate (source `206ad5076671078588f9067d02ca4a30bcae266e`,
manifest `024b8295dd00bf026810abcfe3a43b218c4772348fb89666bb6959715ec27fd2`)
was retained in `candidate-history/alpha22-before-bluetooth-fix`. Only the native
session package was rebuilt; the other ten final packages are byte-for-byte
identical. The corrected package was reinstalled with APT and the complete final
installed set was checked against its new manifest. The tested upgrade sequence
was alpha21 → initial alpha22 → corrected native alpha22; it is not described
as a separate direct alpha21-to-final-set run.

The actual Home page left loading after the deadline. Starting a real virtual
HCI controller and BlueZ afterward recovered that same page to Ready to connect.
Removing the controller returned the no-adapter state. A real-system-bus model
check measured the absent-owner result at 5.087 seconds; closing another model
before the deadline removed the timer and produced zero post-close callbacks.

Other desktop clients reactivated BlueZ after the first cleanup stop. A temporary
runtime service mask bounded fixture cleanup, then a normal reboot cleared that
mask and restored the original enabled/inactive hardware-conditioned service.
The virtual controller's generated `settings` and `attributes` files were removed
only after checking their exact address, names, non-symlink status and timestamps
from this test. No controller, permanent override or runtime mask remains.

The final native package set booted through signed shim/kernel with Secure Boot,
and native password login succeeded. The unchanged rebuilt locker had also passed
incorrect-password rejection and normal unlock after a fresh boot, with its mapped
binary hash checked. Final package/runtime hashes, clean dpkg state, data/accounts,
preferences, network/service policy, original PAM/default GDM and EFI/Boot/lockdown
checks passed. No new Python callback error appeared in the current native shell;
existing software-renderer EGL warnings remain. A bounded eleven-archive delivery
scan found no matching private-key/token markers, private-state paths or runtime
QA references; it is not a universal security certification.

GNOME removal was simulated against the final set and still removes Home and the
native session. No removal ran. Permanent greeter failure policy, complete native
settings/accessibility, Qt appearance, the previously reproduced deep-suspend VM
failure, physical hardware and complete signed migration/fresh-install gates stay
open. No new performance gain is claimed. Evidence files start `native-alpha22-`.

The final guest-requested poweroff **failed the helper's 45-second deadline**.
The guest later completed poweroff without QMP quit/reset or a host kill; control
sockets disappeared and the disk's read-only QCOW2 metadata check passed. The
intermediate screenshot showed shutdown branding, and the guest agent stopped
accepting commands during shutdown. Exact duration and cause were not measured.
This is an unresolved latency finding, not a passing fast-shutdown test. No
global service deadline, firmware or sleep-policy workaround was introduced.

### Final alpha21 route and delivery audit — December 9

The frozen package set remains unchanged. A real `Super+K` search for Sound,
followed by activating the selected Sound setting, closed Ask without opening
settings. Its journal records `Running gnome-control-center is only supported
under GNOME and Unity, exiting`. Source inspection confirms that `compass.py`
still directly launches GNOME Control Center for eight device-setting actions.
This is a reproduced native-session usability defect, not a missing audio service.

Launching the existing `saffroncore-welcome --device-panel sound` route in the
same native session opened Home's actual Sound dialog with the installed HDA
output/input controls. No sound preference was changed. Home was closed and its
transient QA service collected. Repair the Ask actions through Home's existing
validated `--device-panel` interface; use canonical nested targets such as
`system/datetime` and `system/users`, preserve fallback-session behavior and test
every affected search action. This fix has not been included in alpha21.

The first QA typing sequence ran before the fresh Ask window was ready and
left an empty query; it is not evidence of a search-result activation. The
confirmed screenshots show the Sound query/result and the subsequent empty
desktop. A process-presence probe returned nonzero because all queried apps had
exited; the journal and visible result establish the actual failure. Evidence is
`native-final-ask-sound-*` and `native-final-home-sound-direct.png`.

A separate read-only scan of all eleven frozen Debian archives verified their
original hashes and version identities, then checked installed paths, modes,
special files, private-key/token markers and disposable QA references in runtime
files. No issue matched those checks. License/notice paths were inventoried.
This bounded scan does not certify the absence of every possible secret or
recursively inspect compressed third-party source archives. It does not replace
release acceptance. Record: `native-final-package-boundary-20261209.json`.

### Post-freeze alpha21 alternate greeter investigation — December 9

The unchanged custom Qt Quick theme was also evaluated with Debian SDDM's
`x11-user` greeter mode, using the installed Xorg 21.1.16 package. The greeter
display server is separate from the user's Wayland desktop. Xorg, its helper
and the visible greeter ran as the unprivileged `sddm` user, with TCP listening
disabled. The existing Xorg wrapper policy was not edited. The configuration
was confined to the disposable VM; default-display-manager remained GDM.

**This alternative failed isolated greeter-crash recovery.** SIGKILL of the
actual greeter PID left no replacement after 10.054 seconds. The SDDM journal
reported `HELPER_SUCCESS`, matching the failure class previously found in the
unpatched Wayland helper. This path used Debian's X11 helper, not the optional
patched Wayland helper. No successful post-crash login or permanent-failure
recovery is claimed. SDDM was stopped, the exact QA configuration was removed
and GDM restored. No alternative backend, helper patch or production default
was introduced. Evidence is `native-greeter-x11-*`.

### Post-freeze alpha21 application checks — December 9

These additional checks use the unchanged eleven alpha21 packages from source
`1b3e45bda0f21db59f714d134c0035894fa53055`, manifest SHA256
`232ea0358cb26ef7b0472422af4bf36955799ba1333f85ddca4834e4f80be1bd`.
This is a documentation follow-up; it does not replace or rebuild frozen bytes.

The alpha10 GTK Flatpak tests below are historical passing coverage, not missing
work: removable Flathub defaults, real editor launch, restricted file selection,
save/cancel, light/dark appearance and notifications were exercised there. The
following are new sandbox screen-sharing and Qt tests against installed alpha21.

An actual `org.gnome.TextEditor` sandbox ran a QA ScreenCast client using its
runtime's Python/GI and GStreamer. This is an API integration test inside that
sandbox, not a screen-sharing feature of Text Editor's own interface. Direct
access to a private host fixture was denied. The only shared QA directory was
explicitly scoped. Cancel returned a nonzero response without a stream; explicit
Share returned a PipeWire node and a captured 1280-by-800 desktop frame. A new
request while already locked was rejected. After consent followed by locking,
the captured frame showed only the branded locker, without the Shelf or a private
notification. This single-frame check does not establish every continuous-stream
timing or all clients. The initial QA click accidentally deselected the sole
preselected output; the corrected selection and explicit Share passed. No product
change is attributed to that test mistake. QA clients, markers and private files
were removed; both Flatpak repository configuration hashes were unchanged.

KWrite 26.08.3 from Flathub, commit
`e2375278b613f06dced10107a51a804ce112a99c8bc40cc1defeddbe3320e5e6`,
ran on forced native Wayland with KDE runtime 6.11. Flathub's signed install log
was retained. KDE lists LGPL-2.1-or-later for the application; this QA installation
is not included in SaffronCore packages. The initial command-line-only filesystem
restriction denied direct access, but the picker returned the host path without
a document grant; reading/saving that file failed. Repeating with an explicit
per-user Flatpak override produced a document-portal path and read/write grant.
The visible editor then opened, edited and saved the exact host fixture bytes;
picker cancellation also returned to the editor. The override and that exact
grant were removed afterward. The launch-only restriction discrepancy remains
unresolved; it is not called a successful restricted file workflow.

Source review found a matching limitation: portal 1.20.3 asks
`flatpak info --file-access=PATH APPID` whether a document grant is needed. That
per-application check does not receive a particular launch's extra arguments.
Its fallback likewise reads installed metadata and persistent overrides. This
is consistent with the observed difference; no portal patch was shipped. See
[the versioned document-portal implementation](https://github.com/flatpak/xdg-desktop-portal/blob/1.20.3/document-portal/document-portal.c#L577).

The settings portal returned the correct light/dark values inside the Qt sandbox,
but KWrite's default appearance did not follow them. The runtime's
`xdgdesktopportal` theme followed the initial preference after a fresh launch;
live switching left inconsistent colors, including low-contrast menu text.
`gtk3` and Fusion probes did not establish consistent live integration. These
were temporary QA environment variables, not a shipped global override. The
exact original appearance setting was restored. Newly installed KWrite/KDE and
25.08 runtime refs were removed explicitly, preserving the pre-existing GTK
application and runtimes. Qt appearance parity remains an open acceptance gate.

### Post-freeze alpha21 suspend investigation — December 9

One real QEMU ACPI S3/deep-suspend cycle was triggered through systemd/logind.
The root QA trigger tests the sleep lifecycle, not a native power-menu action or
its polkit prompt. The journal records the lock service ready at monotonic
1173.370151 seconds, before kernel suspend entry at 1173.480100. QMP confirmed
`suspended`; after `system_wakeup`, the same native shell process survived and
the compositor reported locked. An incorrect password was rejected. The initial
correct-password attempt ran during PAM's failure delay and the helper's one-second
assertion was premature; a later normal PAM entry unlocked successfully.

**Visible resume failed.** The virtual display remained inactive even though IPC
and authentication were responsive. A kernel worker blocked in
`virtio_gpu_queue_fenced_ctrl_buf`; attempting a VT switch additionally blocked
in `console_lock`, and a normal reboot request did not progress. After saving
logs and syncing the disposable guest, a QMP reset recovered the VM. No claim of
visible lock-screen privacy or usable resume follows from the IPC result alone.

Repeating the actual deep-suspend cycle in the existing GNOME Wayland fallback
on the same VM reproduced the inactive display and a kernel worker blocked in
the same virtual-GPU function. GNOME's screen-saver API reported locked. This
narrows the investigation to a shared VM/graphics path; it does not establish the
underlying cause or certify native suspend on physical hardware. No firmware,
kernel, system sleep-policy or native runtime workaround was applied. Preserve
`native-suspend-*` screenshots, journals and task records as failure evidence.

After recovering from both experiments, a fresh native password login succeeded.
All eleven installed identities and runtime hashes still matched frozen alpha21;
personal files, Notes, account/password hashes, preferences, network profiles,
service policy, PAM/default GDM, every EFI file and Boot variable were preserved.
Secure Boot and kernel lockdown remained enabled. Temporary Flatpak overrides,
document grants and QA files were removed, and its installed app/runtime list
and both repository configuration hashes matched the baseline. This recovery
check does not turn the failed visible-resume test into a pass.

### Alpha21 Unicode lock-screen feedback — December 9

A real Home/German-layout test of frozen alpha20 successfully authenticated a
Unicode password with punctuation, but its five codepoints drew seven dots because
presentation used UTF-8 byte length. Alpha21 adds display-only metadata alongside
the existing input operations. Append/deletion/clear update that count; byte
capacity, credential transport, PAM, secure buffer handling and authenticated-only
unlock remain unchanged. The renderer reads only length metadata. This counts
codepoints, not multi-codepoint grapheme clusters, and retains the twelve-dot cap.
Alpha20 remains frozen at source `45f7c4bd8ec28f2f5b3e6bce30cd32c3e6957808`,
manifest SHA256 `ef8dbf7036abf171ef43713badfc463602481cd2d04a34a774734abeec9533e5`.

The package build compiles the actual patched input code under AddressSanitizer
and UndefinedBehaviorSanitizer. UTF-8 of one through four bytes, deletion, empty
Backspace, full-buffer refusal and zeroization passed. The initial standalone
test compile missed Meson's generated config-header directory; the recipe now
locates that generated header explicitly. The test executable is not installed
or linked into the locker. Test sources use synthetic data, not QA credentials.
The delivered locker retains PIE, full RELRO, stack protection and non-executable
stack policy; no sanitizer runtime is a delivered dependency.

All eleven packages were upgraded in place from alpha20 while the compositor was
locked. Its PID stayed unchanged. After installation the active lock process still
mapped the exact frozen alpha20 executable, and the session remained locked until
PAM authentication. The initial PID helper accidentally queried the system manager
and returned zero; the corrected user-manager query and mapped-executable hash
established the real retained locker. The next lock ran the updated executable.

Installed Home selected German. An incorrect password stayed locked. Actual QEMU
keyboard input produced the Unicode password: screenshots show five dots, then
two after deletion across multibyte characters. Retyping the suffix authenticated.
Caps Lock was visibly identified. The existing ten-second timeout and Control+U
cleared both input and feedback without unlocking; empty Backspace and subsequent
correct password worked. Exact original QA password hash/aging and layout overrides
were restored before preservation checks. No test account password ships.

Four forced crashes reached the existing bounded retry limit while the compositor
stayed locked. The recovery password screen started, a duplicate lock request kept
that same client, and normal PAM authentication unlocked. Headless output add/remove
during lock preserved the compositor, hid a delivered notification on the inspected
primary output, and left App Library usable after unlock. Secondary-output pixels
and physical docking are not certified by that test.

The alpha20 pending-clock-read exit helper had queried the system rather than user
service manager. Its exit assertion alone was invalid. Repeating it against the
actual user service and /proc showed a live Home PID before the paused-service
request, inactive service and absent PID after closure. Timedated was resumed.
This explicitly corrects the earlier evidence without rewriting its frozen files.

All eleven installed package identities and inspected runtime/Home hashes passed;
data, notes, account/password hashes, preferences, network profiles, service policy,
PAM, GDM default, EFI/Boot variables and Secure Boot/lockdown were preserved. The
current APT removal simulation still removes Home, the native session and GDM with
GNOME, so removal remains unsafe. No public release, feed change or new performance
claim. Accessibility, other input methods, physical hardware, remaining Home parity,
package separation, permanent greeter failure handling and final ISO/OTA gates remain.
The final package set also rebooted with Secure Boot enabled, accepted a fresh
native password login and passed the EFI/Boot/lockdown check again. Returning to
active GDM was observed after 43.723 host seconds including test waits/polling;
this is not a precise boot benchmark or an improvement claim.

### Alpha20 date, time and clock integration — December 9

Native Home now uses systemd-timedated and interactive polkit for date/time.
No root helper or policy exception is added. Debian tzdata supplies time zones;
the hardware-clock UTC/local-time policy is preserved. Alpha19 remains frozen at
source `6a4ae7f9091f57d16b7b485bfaeb40ae8345cd3c`, manifest SHA256
`487348c0f34e53127239ca560701595fef8ea42c54a38cbcde940f54f13ba58b`.

Installed UI checks covered searchable zone selection, confirmation cancellation,
Chicago application and New York restoration. The initial missing ComboRow search
expression was fixed. The long-running Shell initially retained libc's old zone;
an event-driven /etc/localtime monitor now refreshes it after atomic replacement.
After a fresh native login, Home/Shelf changed zones together without logout and
the custom PAM lock screen displayed the same time. Original zone files and exact
clock-format/date/weekday overrides were restored, including previously unset keys.

The inherited GNOME polkit rule allows active sudo users to configure time without
another password. To test stricter authorization, only that exception was renamed
temporarily in the disposable VM. Existing timedated auth_admin_keep then showed
real password prompts. Cancel preserved time zone, manual time and NTP state;
correct administrator authentication authorized each. The rule was restored with
identical bytes/mode. No test policy ships. Subsequent authorization caching is
polkit's existing behavior, not a new Home mechanism.

The actual manual-date UI rejected New York's March 8, 2026 02:30 gap. November 1
at 01:30 required choosing an occurrence; Review showed the selected EST UTC-0500
time, and Cancel did not write it. Five boundary tests cover gaps/repeats, UTC
epoch, leap dates, supported years and Lord Howe's half-hour transitions. Real
manual-time authorization cancellation changed the measured clock offset by only
0.00001013 seconds; approval applied a 99.5-second adjustment. QA restored the
original realtime plus elapsed monotonic time, not a stale timestamp. The compact
manual controls were inspected. Actual 12/24-hour, date and weekday settings
updated the Shelf; the secure locker displayed 21:58 and accepted PAM unlock.
An initial subsecond lock screenshot preceded the locker; the retained final
image waits for the compositor's locked state and visible presentation.

The baseline had no supported NTP provider, accurately shown by a disabled switch.
After APT simulation, only systemd-timesyncd 257.13-1~deb13u1 was temporarily added.
Real Home actions disabled/stopped and enabled/started it; timedated reported
synchronization. The QA package/new account/group were removed. CanNTP/NTP and
original account/group lists were restored. Kernel NTPSynchronized can remain true
after removal; it does not mean automatic time remains enabled.

A runtime-masked service disabled actions and recovered on Refresh. The initial
failure view incorrectly showed the first time zone; the final installed package
shows unavailable information without a fabricated selection. That changed path
was rerun. A paused service produced the bounded read error, observed by 6.129
host seconds including overhead. Closing all Home windows during a pending read
exited the client; the service was resumed and runtime mask removed.

A settled 20-second software-VM sample measured Home/Wayfire/Shell at 0.0% of one
CPU core and PSS 188.903/127.005/225.257 MiB. This is not a matched comparison or
physical hardware/battery improvement claim. All eleven installed identities and
inspected runtime/Home hashes matched local packages. Data, notes, account/password
hashes, preferences, network profiles, persistent service policy, PAM, GDM default,
EFI/Boot variables and kernel lockdown passed preservation; Secure Boot stayed on.
The final installed set rebooted through GDM and accepted a fresh native password
login; EFI/Boot/lockdown checks passed again. Timedated had converted an absolute
zone symlink to an equivalent relative link; QA restored the original link text
after verifying both resolved to the same zone. Existing MATE polkit-agent GTK/
GTask warnings occurred despite successful cancellation/approval. They remain
recorded in the reboot journal and are not claimed fixed by this panel.

Non-US/assistive authentication, physical RTC/dual-boot behavior, hardware tests,
complete Home/accessibility parity, package separation, permanent greeter failure
policy and signed migration/fresh-install acceptance remain open. GNOME/GDM and
public feeds remain intact. This is not production release acceptance.

### Alpha19 Bluetooth in Home — December 9

The native Home panel now uses the existing system BlueZ service for adapters,
discovery, pairing, connections and saved-device permissions. Original GTK and
D-Bus code adds no driver, root helper, default pairing agent or always-running
Bluetooth UI. The state cache and rendering work are bounded and event-driven.
Alpha18 remains frozen at source `1eb1737c8f00ca1c826cd7d1502085bbc0364c6c`,
manifest SHA256 `bf61cbd3fd8b6cefd1817a40657ac5d0107a54b7b6b645108b922b9f4c687942`.

The disposable QEMU guest uses real BlueZ 5.82-1.1, Debian's signed hci_vhci
module and btvirt virtual controllers. These are real kernel/D-Bus transactions,
not mocked service replies. The peer auto-approves only a fixed virtual device
inside the QA guest. It is absent from source packages and runtime dependencies.
Initial adapter/model and pairing checks used a development preview; the actual
installed Home panel was then tested separately against the packaged modules.

Installed UI checks cover discovery, numeric-comparison cancellation/approval,
connect/disconnect, radio power, explicit trust, block/unblock, and confirmed
forget. Canceling Forget preserved the pairing; approving removed it and a new
search rediscovered it. Pairing left Trusted false. A temporary error banner
shifted UI coordinates in an initial test; visual inspection caught the stale
click and the radio test was repeated from a known panel state. Disconnect and
lock tests also needed state polling rather than fixed subsecond assumptions.

A real pending-discovery close test initially failed: closing the client while
BlueZ was starting discovery left scanning active. The corrected code awaits
the start reply, then stops that request before disconnecting. Each teardown
call is bounded to five seconds. Home holds application lifetime only while
that cleanup completes. Five consecutive pending-start closes passed with all
private connections closed and discovery released. Another real client kept
scanning when Home stopped its own request; closing the last scanner stopped it.
The normal 30-second GLib discovery timer stopped scanning after 29.839 measured
seconds in that run. A packaged-Home test paused bluetoothd, started discovery,
closed every Home window, then resumed bluetoothd: cleanup finished and the
application exited without a resident helper or ongoing scan.

The installed panel handled service loss/restart and virtual adapter removal/
reconnection. Ordinary service stop was automatically reactivated through D-Bus;
the unavailable-service case therefore used a temporary runtime mask in the VM,
removed in a finally block. The visible panel disabled unavailable actions and
recovered with the returned service. Unrelated user processes were rejected by
the existing system-bus policy; another root client's direct Agent1 request was
rejected by the agent's BlueZ-owner check. No unsolicited prompt appeared.

The custom PAM lock screen hid a pending pairing dialog. Clicking the former
approval position while locked did not pair; normal password unlock and explicit
approval then succeeded. Pairing does not bypass the compositor lock boundary.
The original 60-second confirmation deadline competed with BlueZ's own timeout
and produced a generic failure message. The final agent deadline is 45 GLib
seconds, with an explicit expired-confirmation message. The final installed
Home run canceled after 47.874 host seconds from the prompt screenshot, left
Paired/Trusted false, and successfully paired on explicit retry. Installed-byte
and preservation results are retained with this checkpoint's evidence rather
than inferred from older versions.

Virtual-peer A2DP/HFP profile errors remain in the journal, alongside the existing
software-renderer EGL warnings. Device1 connection success does not certify
headset audio. Physical radios, BLE/privacy behavior, audio profiles, keyboard
pairing, legacy PIN/passkey/display-only branches and physical suspend/reconnect
still need acceptance. Home is an on-demand agent for explicit local requests;
unsolicited incoming pairing outside it is intentionally not auto-approved.
No physical performance gain or complete GNOME replacement is claimed.

A single settled 20-second software-VM sample measured Home/Wayfire at 0.0%
of one CPU core and the shell at 0.05%. PSS was 215.525/129.527/212.076 MiB
respectively. This was not a matched before/after, battery or hardware benchmark.
All eleven installed package identities and inspected runtime/Home hashes matched
the final local artifacts. Personal fixtures, notes, account/password hashes,
preferences, network profiles, service policy, PAM, GDM default, EFI files,
Boot variables and kernel lockdown were preserved; Secure Boot stayed enabled.
The two verified virtual-controller directories and QA controller/peer processes
were removed. The QA-loaded Bluetooth modules were unloaded and the original
empty bond store plus inactive/enabled Bluetooth service state were restored.

GNOME/GDM, current user data and the public feeds remain preserved. Remaining
Home/accessibility parity, package ownership separation, permanent greeter
failure policy, signed migration and fresh-install/hardware gates are open.

### Alpha18 native pointer controls — December 9

Home now contains native Mouse & touchpad controls using the existing saved
GSettings preferences, Wayfire and libinput. The connected-device list is
collapsed by default. No additional daemon, driver or global input capture was
added. The original input module is included with full source and build recipe.
Alpha17 remains frozen at source `6318a1c11f317a30121623e289efa57770379ef9` and
manifest SHA256 `6eeead648aed1e99fbec560bed2fab1df8dc6403cf475fa2b80ef99eb44c54a9`.

The first live package upgrade exposed a real compositor failure: the old
session regenerated its template from updated files and loaded the new module
without startup metadata. The initial option-wrapper constructor terminated the
desktop. The corrected module validates typed option availability before using
wrappers and reports that a fresh login is required if metadata is missing.
The new session supervisor also freezes its template for one session lifetime.
The disposable VM was returned to frozen alpha17, logged in, then upgraded to
the corrected eleven alpha18 packages. The compositor PID stayed alive across
the upgrade and the session remained usable. A separate test changed the on-disk
template temporarily: a mouse preference still applied, but the new template
was deferred and the compositor PID stayed unchanged. Original bytes and exact
user overrides were restored. A fresh password login loaded the complete module.

Real kernel uinput devices were identified by udev/libinput as a mouse and an
I2C touchpad. Twenty-two preference transitions reached actual libinput state:
separate speeds, acceleration and scrolling, independent button handedness,
tapping/dragging/button order, typing suppression, click/scroll methods and
send-events modes. A visible Wayland client received primary/secondary clicks
and opposite scroll directions after settings changes. Tap disabling and full
touchpad Off suppressed taps; On restored them. This is virtual hardware
coverage, not a physical Acer/Intel/AMD input certification. External-mouse
automatic policy was read back; physical last-mouse removal remains untested.

Real Home mouse clicks changed speed, scrolling, handedness, tap/drag controls
and tap button order. Touchpad Off was reversed using only keyboard input.
Screenshots show dependent tap controls disabled and the local button test
responding. Opening Home preserved preferences. An installed-panel test with
an unavailable IPC endpoint showed an error, disabled controls and blocked
writes; this failure case used a disposable host window rather than full Home.

Removing/recreating the virtual devices while locked reapplied saved speed and
Off policy without unlocking. An incorrect password stayed locked; correct PAM
authentication unlocked. The custom clock/greeting/password screen remained
visible. Exact original user overrides were restored after each test. A single
20-second settled VM sample recorded 0.0% of one CPU core for Home and Wayfire,
with unchanged input-policy generation; PSS was 309.815 MiB and 118.245 MiB
respectively. These are narrow software-rendered VM observations, not a claimed
performance improvement or battery/physical-hardware benchmark.

Final installed-byte, preservation and firmware checks are recorded alongside
the frozen checkpoint. GNOME/GDM remain because settings/accessibility parity,
package separation, permanent greeter failure policy, signed migration and
fresh-install/hardware gates are incomplete. No public release or feed change.

### Alpha17 native screen-sharing consent — December 9

Eleven local packages introduce an original GTK consent window over the existing
xdg-desktop-portal-wlr/PipeWire services. Alpha16 stays frozen at source
`478c6908e1762a6aee21eaa31ba726728987fa3c`, manifest SHA256
`b02058912f25e98ee5c651c39bd010d081927ea3d40ec44ae2ecc6395be43e72`.
No public release, signed native migration, ISO or GNOME removal is claimed.

Real installed portal tests passed Cancel, Escape, window close, keyboard Share,
actual granted PipeWire frame capture, and rejection when already locked. The
visible prompt follows light/dark appearance and uses the existing logo/Inter.
Stopping the backend while its prompt was open removed the chooser and returned
portal failure code 2 without a stream. The frontend reactivated the service, so
systemd reported the stop job canceled; this was not a permission grant. A second
concurrent installed chooser exited without output in 0.105 seconds. Invalid,
oversized and incomplete input was rejected; incomplete stdin timed out in 2.127
seconds. The untouched real two-minute GLib consent deadline returned cancellation
after 133.69 host seconds in this VM. No chooser process remained after closure.

An initial multi-monitor test exposed GTK's automatic selection on focus/hotplug.
Its first stale-click test also used an outdated button coordinate; visual review
caught that false positive. The final implementation uses explicit grouped
choices, keeps Share disabled without a choice and clears a removed selection.
Final screenshots show the selected virtual second output, its removal, and the
disabled Share button under the corrected click. Escape returned code 1 with no
stream. The list height was also corrected so both choices are visible. Headless
hotplug is not physical multi-monitor certification.

The first granted idle capture timed out after 15 seconds. Visible desktop damage
allowed the next capture; both slurp and the new prompt captured an idle frame
after restarting the services, and five subsequent consecutive idle captures
passed with the packaged backend. This remains an intermittent observation with
no proven cause or fix. The QA client now records capture failures and times out
as failure instead of leaving a callback exception unaccounted for. Public portal
GLib warnings also remain in logs for investigation; no clean-journal claim is made.

A real source selection was accepted while unlocked, then capture Start was held
until the native locker acknowledged protection. The granted PipeWire frame
contained the branded clock/greeting/password screen, without the prior desktop
or notification. Actual PAM unlock passed afterward. This is one visible-primary
transition test, not a proof for every frame race, GPU, second monitor or app.

The chooser has no verified requester identity or per-request lifetime signal.
Its lock check is not atomic with capture authorization and does not revoke an
existing stream. A canceled/exited requesting app can leave an unconfirmed prompt
until timeout. Persistent sharing indication/Stop, physical capture compatibility,
screen-reader and other accessibility acceptance remain work. Existing branded
authentication, battery behavior and GNOME fallback remain; their alpha12/14/16
evidence is historical where it was not exercised again.

Evidence: `native-alpha17-*`. New payloads stay unsigned development artifacts.
The established recovery bundle still embeds six components and is not a native
migration bundle. GDM remains default; native Home parity, greeter permanent-failure
policy and final installation/migration gates still prevent GNOME retirement.

Final native logout returned to GDM after its normal transition; an early two-
second screenshot was still black, and the later ready screen is retained.
Fresh password login and another granted frame passed. An initial status probe
used the wrong settings-service name; the actual package owns
`xdg-desktop-portal-saffroncore.service`, not the guessed name. Final installed
identities/runtime hashes matched all eleven local packages; the last native
rebuild changed documentation only. Files, notes, account/password hashes,
preferences, network profiles, service policy, PAM, GDM default, original helper,
EFI files, Boot variables and integrity lockdown matched the recorded baselines.
Secure Boot remained enabled. The native shell's current-session log had no Python
callback traceback; this does not erase the separate portal warnings above.

### Alpha16 sign-in recovery and idle rendering — December 9

Eleven local development packages add the optional unprivileged SDDM Wayland
launcher correction. Alpha15 remains frozen at source
`ab14385aa9ea684b10a96164df864c48daf640eb`, manifest SHA256
`0569d0267a921a150bf30fda3f74ffe8116fc421cf4c6a26db67c0fd78c0371c`.
No public ISO, signed native OTA, feed change or GNOME removal is claimed.

The pinned launcher now reports abnormal greeter exit, failed greeter launch and
unexpected compositor exit to the existing daemon. Cleanup preserves the first
result; successful login completion still reports success. A two-second failure
delay avoids a tight loop, but does not impose a retry budget on the unchanged
daemon. Root execution is rejected in release builds. No PAM/root-daemon/password
verification source changes are made. The generated header contains the unchanged
upstream exit-status enum; it avoids unrelated QML authentication build inputs.

Real installed SIGKILL tests against the Qt Quick greeter and Weston returned
new working password screens in 3.579 and 3.418 seconds respectively. Wrong-password
rejection and successful native login passed afterward, and again after a real
restart. A real GNOME Wayland login/logout also passed; native lock/network-agent
units were inactive in GNOME. The remembered GNOME session survived restart and
native was selected explicitly for the subsequent test. Keyring unlock and actual
polkit Cancel/accept returned the expected denial/success. Native PAM lock/unlock,
ordinary logout and return to the custom greeter passed with the installed set.

Headless Weston process tests passed normal greeter completion, nonzero child
exit, missing greeter executable, unexpected clean compositor exit and missing
compositor. These test process supervision, not password authentication. Actual
package removal restored the original Debian helper bytes/mode and diversion list;
reinstallation did not restart the active display manager. Original PAM files and
default-manager selection stayed unchanged by that package. The experimental
default selection used for the reboot test was made explicitly in QA and restored.

The theme now uses a steady cursor delegate. Two 20-second focused-caret VM
samples measured 5.9% and 6.3% of one CPU core with the blinking caret. The steady
probe measured 0.0%; the final installed theme measured 0.35%. The repeated
baseline/final account-plus-manager PSS was 314.510/314.938 MiB: no RAM reduction
is claimed. The unfocused/menu sample is retained but is not a matched memory
comparison. Username editing, long masked input with cursor movement, select-all
clearing, password rejection and actual login were exercised on the final theme.
These are narrow software-rendered sign-in observations, not desktop, battery,
touchpad or physical-GPU benchmarks.

The final helper package rebuilt in an independent temporary directory with
identical SHA256 `28b7c0e982a64efc692fe43e65ea7dce2c317538fb12b7fa6ad95a6c764697e7`.
Build paths are mapped; PIE/RELRO/immediate binding and stack-protection imports
are inspected. The full pinned upstream archive, Debian patch archive/descriptor,
licenses, exact integration patch, derived enum and build recipe are included.
Initial standalone build failures (Make unavailable, then unrelated Auth.h QML
headers) were corrected by using Ninja and extracting only the upstream enum.
An early install-status assertion ran before initramfs generation finished;
waiting for actual unit completion and verifying the dpkg database passed.

GDM remains the final default and GNOME remains installed. **Persistent failure
is still a blocker:** the unchanged SDDM daemon can retry a permanently failing
Wayland greeter indefinitely. The exact SDDM dependency also needs a maintained
security-upgrade policy before production use. Input layouts, OSK/screen readers,
MFA, greeter multi-monitor behavior and physical suspend/hardware remain open.
Native Home parity and final ISO/signed migration acceptance remain separate gates.
Desktop battery logic is unchanged; alpha12 laptop evidence remains historical.

Evidence: `native-alpha16-*`, including failed early checks and later installed
results. Recovery still embeds the six established components, not the five
native additions; it is not a native migration bundle.

Final GDM/native password login passed after restoration. All eleven installed
identities and runtime hashes matched the inspected artifacts. Personal files,
notes, account/password hashes, groups, preferences, network profiles, service
policy and PAM files matched their pre-stage records. Secure Boot remained enabled;
every recorded EFI file/Boot variable and kernel lockdown state matched. The last
theme rebuild changed documentation only; its tested QML was unchanged. No Python
callback traceback appeared in the final native session. The renewed APT removal
simulation still includes Home and the native session; it is not safe to remove
the GNOME dependency set yet. No removal was executed.


### Alpha15 independent sign-in theme — December 9

Ten local development packages add the original SaffronCore Qt Quick sign-in
theme, retaining the logo, Orbit wallpaper, Inter and warm translucent clock card.
Alpha14 is frozen at source `2b67de5459c5061b29d0cc657a4986c832de13c2`, manifest
SHA256 `15dc3205385ddeb2f4ade16ef074df4c2f9675cfa35fb1e172816a91baae0dec`.
The theme installs no PAM policy and does not select a display manager. Debian's
SDDM/Weston dependencies were installed only in the disposable VM for evaluation.
GDM and GNOME remain installed; GDM's exact default-manager setting and symlink
were restored after testing. No production release, ISO or signed native OTA exists.

Actual SDDM Wayland tests passed incorrect-password rejection and normal password
login to the native desktop, including a repeat after a real confirmed restart
with SDDM temporarily selected as default. Canceling restart left the session
unchanged. Secure Boot, integrity lockdown, recorded EFI files and Boot variables
matched after restart. The login keyring was unlocked; real polkit Cancel denied
authorization and correct authentication succeeded. Native PAM lock/unlock and
file chooser selection/cancellation worked after SDDM login. Screen-sharing's
first same-position click canceled selection; moving the pointer before choosing
captured a real PipeWire frame. Both results are retained: the existing slurp
interaction still needs improvement; it is not a flawless portal result.

Two temporary locked accounts exercised empty-real-name fallback, literal display
name markup and keyboard account selection. The session menu fit within the
screen; the explicit username path opened a real GNOME Wayland session. Home's
existing GNOME device-panel routing passed there (not native settings parity).
Native lock/network-agent units stopped, the GNOME portal provider ran, and the
remembered session was respected. Temporary accounts and their homes were removed;
all original account hashes, groups, data, notes, preferences, network profiles
and service policy matched. SDDM's new system account is the intentional exception.

Removing only Main.qml invoked SDDM's embedded recovery theme, which completed
real native password login. An administrator wallpaper URI initially failed in
that embedded theme; changing it to file:/// fixed rendering on a repeated theme
failure. The original Main.qml was restored byte-for-byte. The SVG plugin was an
initial missing dependency and is now explicit. Native text rendering removed
visible colored fringes in this software-rendered VM. These are recorded fixes,
not silently discarded early failures. Final runtime/theme hashes and all ten
package identities matched the inspected artifacts after GDM/native return.

**Recovery gate failed:** killing the actual greeter with SIGKILL left the SDDM
daemon active without a new password window. Its unprivileged Wayland helper
reported success despite the child crash. Manual SDDM restart recovered it;
the planned compositor-crash test was not reached. See
`native-alpha15-greeter-crash-initial.txt` and `.png`. This checkpoint must not
replace GDM. A helper correction is a separate stage, followed by real failure,
successful login, logout and restoration tests. The final documentation-only
theme rebuild records this failure; QML/runtime bytes did not change afterward.

Evidence is `native-alpha15-*` and `native-portal-alpha15-*`, frozen separately.
No idle-memory, battery or responsiveness improvement is claimed for the greeter.
Desktop battery detection is unchanged; alpha12's emulated laptop evidence is
historical, and this VM is battery-free. Non-US layouts, OSK/screen readers, MFA,
physical suspend/graphics, multi-monitor greeter and real hardware remain open.


### Alpha14 native SaffronCore lock screen — December 9

Nine local development packages add an original lock-screen presentation around
pinned Swaylock 1.8.2. Alpha13 remains frozen at source commit
`16cc94c2b212f220d8fe21fd29caeea3cb1e5768`, manifest SHA256
`651030a577a0df8bc0b99be9a7e0b7ab983e5bd04d13e9af43a8ce866e1906a7`.
No signed native OTA, ISO, production publication or GNOME removal is claimed.

The installed native lock screen retains the existing logo/Orbit wallpaper and
adds a translucent clock card, real display-name greeting, password dots,
keyboard layout and actual PAM failure/checking feedback. Home exposes its
existing clock, glass, date and greeting preferences to the native session,
plus a local PNG/JPEG wallpaper picker and real lock preview. The file chooser's
Cancel preserved the preference; choosing a path containing spaces and toggling
minimal/compact/date/greeting controls changed the actual locked display. All
preferences and the temporary image were restored afterward. This is translucent
glass, not a live blur of private application windows. No animation loop runs.

PAM/password sources remain upstream-owned. The package includes the pinned MIT
source, exact integration patch, original presentation sources, build script and
licenses. Debian's existing swaylock PAM configuration is unchanged. PIE, full
RELRO, immediate binding, non-executable stack and stack-protection imports were
checked on the installed binary. An explicit unlock requires a successful PAM
reply. No credential or QA-only helper is included in the delivered packages.

Actual installed tests passed wrong-password rejection followed by normal
password unlock, Caps Lock feedback, duplicate lock requests, and SIGUSR1,
SIGTERM and SIGKILL recovery. The compositor stayed locked across sampled crash
intervals. An early SIGTERM test exposed systemd's clean-signal classification;
RestartForceExitStatus now covers those signals. Repeated crashes reach a bounded
retry limit and automatically start the original Cairo recovery password screen,
which keeps the same PAM helper and authenticated-unlock gate. Its real password
unlock passed. Readiness is announced only after the compositor acknowledges the
lock. The final ordinary lock acknowledgement measured 0.870 seconds inside the
VM; this is not a physical suspend guarantee or matched performance comparison.

After the recovery-renderer change, the final installed bytes again passed real
PAM rejection/unlock and broken, missing, oversized, symlink and FIFO wallpaper
fallbacks. Those lock acknowledgements took 1.225–1.665 seconds including QGA
overhead. A real headless output was added and removed while locked; the primary
screen hid a delivered notification, the compositor survived, and App Library
worked after unlock. Secondary-output pixels and physical docking were not
certified. In a separate 20.001-second idle sample the locker cgroup consumed
0.0% of one CPU core and 37.167 MiB total PSS. This covers only the locker in a
software-rendered QEMU guest, not the desktop, battery life or a GNOME comparison.

QA corrections are retained separately from product fixes: failure feedback
must wait for PAM's actual delayed response; a shortcut-isolation test left an
ordinary letter in the password buffer, so the disposable unlock helper now
clears it first; systemd 257 retains Result=signal on restart exhaustion, requiring
the real journal/start-limit check; and resetting an already garbage-collected
inactive unit was an unnecessary QA prerequisite. No PAM delay was weakened.

The actual alpha13-to-alpha14 APT upgrade and final reinstall used --no-remove.
All nine installed package identities and native/Home runtime hashes matched
the inspected artifacts. Account/password hashes, personal data, notes, desktop
preferences, saved network files and persistent service policy matched their
pre-upgrade records. Every recorded EFI file and Boot variable was unchanged,
with Secure Boot and kernel lockdown still enabled. The recovery package still
embeds six established components, not the three native additions; it is not a
complete native migration bundle. New development build dependencies belong only
to the disposable QA VM.

Final native → GNOME → native password logins passed. Both native locker units
and the native network agent were inactive in the GNOME session; Home's existing
GNOME settings routing still passed its real row/search checks. A separate cold
boot reached GDM without early QA keyboard input, with Secure Boot enabled.
Its 9.268-second kernel/userspace timing excludes firmware and login. Fresh native
password login, branded PAM lock/unlock, native protocol/surface smoke and actual
notification delivery/dismissal passed again on the final bytes. The current
session's Python journal was clean. These checks do not substitute for a fresh
ISO installation or a signed native migration test.

Before freezing, the upstream license file's working-copy CRLF line endings were
normalized to Git's LF representation. The locker package was rebuilt/reinstalled;
its runtime binary SHA256 was identical. The affected documentation/source match,
installed identity, data, network, policy and EFI checks passed again. No runtime
test is attributed to changed executable bytes from this documentation correction.

Screen-reader/on-screen-keyboard support, arbitrary multi-factor PAM dialogue,
PIN authentication, physical suspend and the independent login greeter remain
open. GDM and GNOME remain available until the full retirement gates pass. The
laptop/desktop battery implementation is unchanged; alpha12's emulated battery
evidence remains historical, not a fresh physical-device result.

### Alpha13 native Wi-Fi checkpoint — December 9

Eight local development packages tested; no production release acceptance. Alpha12 remains
frozen at source commit `0bb9b657293be7a169d01821700b84b7b5ba94f3`, with eight
packages and manifest SHA256
`16e60c72ad56fc92450f9334e072fbcbfc7cd4616383e58e9447445e746817d5`.
The VM initially matched its installed/data/network/service/EFI records.

Home now has a staged native Wi-Fi panel using libnm's asynchronous APIs.
Network selection stays in Home; Debian's existing nm-applet secret agent and
the login keyring handle passwords. The native session starts that agent without
GNOME Shell. A network-agent exit does not terminate the desktop. A new profile
is restricted to the current user, with its PSK marked agent-owned; Home never
reads or writes a wireless password. Existing profiles and NetworkManager/polkit
authorization are retained. Enterprise/hidden-network setup and extra saved
profiles still use the established connection editor during this stage.

An isolated mac80211_hwsim/hostapd access point in the disposable Secure Boot VM
provided a real kernel wireless/authentication/DHCP path. The first actual Home
connection passed: cancelling the password prompt returned to a usable panel;
retrying accepted the credential, acquired an address and passed ping over wlan0.
The profile was private to the user, root-owned mode 600 and contained no PSK;
the real login keyring supplied the exact secret without logging it. The keyring
files used the binary keyring format and did not contain the plaintext secret.
A saved-network Home reconnect did not prompt again.

The real backend lifecycle passed scan, stale-target guards, refusing to forget
an active profile, disconnect/reconnect through the keyring, radio off/on and
handler/timer cleanup. The first QA radio test observed the enabled property
before the device's disconnect event; it now waits for both. A subsequent test
started with the emulated access point still down: a whole-guest radio toggle
also disables the AP in the same kernel/network namespace setup. Restoring the
QA AP and rescanning corrected the test prerequisite. Radio state and AP recovery
are recorded separately; this is not a physical Wi-Fi range, chipset or suspend
certification. Installed hostapd/iw are QA tools, and APT also updated the VM's
wpasupplicant security revision to `2:2.10-24+deb13u1`; these are distinguished
from SaffronCore payload changes.

The final eight alpha13 packages were inspected against source, including the
embedded six-component recovery payload and versioned USB instructions. The
actual alpha12-to-alpha13 APT upgrade installed all eight with no additions or
removals. Installed native/Home/recovery hashes matched the inspected artifacts.
Fresh native login started the packaged network agent. Control Center opened
the actual native Wi-Fi dialog in Home without launching GNOME Control Center.

Installed-byte tests covered actual Home password cancellation/retry, WPA3 SAE
with protected management frames, saved WPA2/OWE/open network switching, real
DHCP, and keyring reuse. OWE negotiated encrypted traffic without a password;
the open-network confirmation explicitly identified unencrypted access. Actual
Forget cancellation preserved the selected profile; explicit Forget deleted
both its NetworkManager profile and keyring secret. The real GTK dialog passed
search/no-results and a 560-by-420 containing-window layout, then passed explicit
no-adapter controls after the QA radios were removed.

The password agent's deliberate SIGKILL triggered its bounded user-service
restart; Home disabled new password-dependent connections until it returned.
Real NetworkManager runtime mask/stop and unmask/start produced explicit
service-unavailable and recovered states. Neither failure ended the native
desktop or changed persistent service policy. These tests used the installed
packages, not mocked D-Bus calls. A genuine network switch now follows its own
active-connection object instead of misreading the previous connection's final
device events as failure.

After restarting NetworkManager, a test launched by QGA/runuser was denied
network control by the normal authorization policy. The same real workflow
passed when launched from a Terminal in the active graphical session. No polkit
exception was added. A QA typing helper initially could not type shell redirect
characters; its wrapper now opens its own log. Another QA switch test initially
waited for any cached AP rather than all required test networks; its prerequisite
now waits for the actual set. Intermediate NetworkManager shutdown events also
required the failure/recovery test to wait for stable hardware/radio readiness.
These failures and corrections are distinct from the desktop implementation.

Native → GNOME → native password login passed. The native network-agent unit
stopped in GNOME and restarted on return. GNOME Home's existing device panel and
search routing remained available; this does not retest every hardware panel.
The isolated AP/DHCP services, namespace, virtual radios, private temporary PSK,
extra profiles and keyring secrets were removed. Only the QA-added hostapd/iw
packages were purged; the Debian wpasupplicant security revision was retained.
Original saved network file hashes, data/account/preference fixtures, persistent
user service policy and EFI/Boot-variable records matched after upgrade/testing.

An invalid `--device-panel` check found that Home reported the error but its
Python entry point discarded GApplication's exit status. The entry point now
propagates that result. All eight artifacts were rebuilt/reinstalled before
freezing; final installed checks passed invalid-panel status 2, actual native
Wi-Fi opening, normal Home close/status 0, fresh session login, PAM lock/unlock,
protocol/notification smoke and artifact/data/network/service/boot identity.
The wireless backend and credential service source remained unchanged by this
entry-point correction; their earlier alpha13 wireless workflows are identified
above, rather than represented as a new physical-hardware certification.

The first clean-boot helper typed before the greeter was ready. Firmware/SMM
startup took longer than usual; queued QA keystrokes then opened GRUB's edit
screen. Escape discarded that unsaved edit, and the unchanged default entry
booted with Secure Boot enabled. No firmware variables or boot priorities were
replaced. A second cold boot, with no early keyboard input, reached the actual
greeter normally. The QA readiness check now precedes login input. Its recorded
7.539-second kernel/userspace startup excludes firmware and login and is not a
matched performance comparison. Root cause of the first firmware delay is not
proven; its diagnostic state is retained.

Password login, PAM lock/unlock, native protocol/surface smoke, notification
delivery/dismissal and a clean current-session Python journal passed. Final
package identities/hashes and data/network/service/EFI checks matched after
restart. The battery-free desktop remains the normal QA profile. Alpha12's
real emulated-battery tests are historical evidence for unchanged battery logic;
they are not fresh physical-laptop measurements. No native OTA/ISO or publication.

### Alpha12 display controls and monitor lifecycle — December 9

The initial installed VM matched all eight frozen alpha11 packages, data/preferences, network profiles
and EFI/Boot-variable records. A first login click occurred before the greeter
was ready; retrying after readiness completed password login. This was a QA
timing failure, not an authentication change. Alpha2–alpha11 remain frozen.

Home now opens a native Displays dialog for resolution/refresh, scaling,
orientation and connected-monitor arrangement. Its independent preview guardian
uses real compositor output management, an exclusive per-session lock and a
20-second confirmation window. Confirmed per-user settings restore on matching
topology at native login; unknown or unsafe files are preserved. Architecture,
recovery behavior and limitations are in `NATIVE-DISPLAYS.md`.

The final installed alpha12 packages passed real Wayfire/GTK tests for stale requests,
invalid modes, refusing the last display's removal, concurrent previews, explicit
revert, the actual 20-second timeout, stdin loss, saving/restoring confirmed
settings, unsupported-format save failure, resolution changes and rotation.
The actual Home window accepted a physical mouse/keyboard scale change; killing
that Home process restored the previous complete monitor state without saving.
A separate actual PAM lock during preview rejected Keep and recovered without
unlocking the desktop or modifying the saved configuration. No QA client or
password is part of a shipped payload.

Virtual multi-monitor tests uncovered two defects during development. A reported
zero-Hz virtual mode was rejected by wlr-randr's explicit refresh argument; the
adapter now uses only that compositor-reported virtual size. A disabled virtual
output can report no modes; Home now explains this and disables unavailable
controls instead of raising an exception. Real DRM-backed Virtual-1 disable/
re-enable with a second Wayfire headless output passed through the actual GTK
controls. Scaling adjusts an adjacent monitor, previews revert, and hotplug
updates monitor selection/controls. A removed monitor during preview rejects
Keep and recovers the remaining display. These are virtual-output tests, not
physical docking certification.

The display work also exposed a pre-existing Productivity Bar lifecycle race:
GTK destroyed the removed monitor's layer windows, then a pending layout showed
them again before the coalesced rebuild. Counts grew after each removal. The
bar now checks monitor validity before rendering/showing and closes idempotently.
Four real connect/disconnect cycles returned the exact original surface counts;
the diagnostic instrumentation remained outside source and was removed from the
VM before testing the fix. The original failure is retained in local evidence.

Real temporary-file tests covered missing, unsupported/boolean-version,
oversized, malformed, non-UTF8, symlink, named-pipe and directory settings files.
They did not block or overwrite their contents. Confirmed saves retained unknown
keys and private permissions; a different monitor identity prevented restoration.

The actual alpha11-to-alpha12 APT upgrade changed eight packages, with none
added or removed. Installed native/Home/updater payload hashes match the inspected
artifacts. Real Home Preview/Keep saved 75% scaling with private permissions;
a full Secure Boot power cycle and password login restored it. The test then
restored the original 100% configuration and removed only its exact, newly
created QA display file. Final installed bytes also passed actual Home-crash
rollback, PAM-lock rejection, SIGTERM recovery, multi-monitor GTK controls and
the four-cycle layer-window lifecycle regression. No code instrumentation or
QA client was included in these packages.

A QA-only ACPI SSDT exposed a battery to the real guest kernel and UPower.
Shelf and Home reported its fixed 55% charge. Toggling Home's actual percentage
switch kept the battery icon visible with the text off or on. Real UPower loss
showed an explicit unavailable icon; recovery restored the laptop battery state.
The original preference and disabled, D-Bus-activated UPower unit policy were
retained. A normal boot without the fixture then passed the corresponding
desktop absence/service-loss/recovery checks. The SSDT lives only in the source
test fixtures and is explicitly supplied to QEMU; no firmware or ACPI payload is
installed on a user's machine. These tests do not certify physical battery life,
charging, lid behavior or suspend on the Acer laptop.

Native → GNOME → native password logins passed. GNOME Home panel/search routing
remained available; that test captures panel launches rather than exercising
every hardware setting. Final native checks passed password lock/unlock,
essential protocols, private IPC, notification delivery/dismissal and installed
hashes. Personal files, notes, account/password hashes, desktop preferences,
ordinary Wayfire configuration, network profiles, EFI files and Boot variables
matched their original records. Secure Boot and kernel lockdown remained enabled.

An earlier exploratory virtual-output sequence showed blank Shelf status icons.
The issue was not reproduced in the clean-client pixel/capture checks: three
hotplug cycles, left/right/below arrangements and physical-output disable/re-enable
retained visible status widgets. Its cause is unproven; no renderer workaround
or universal multi-monitor reliability claim follows from these results. Wayfire's
test-only headless-output removal API also rejects the new output ID after that
virtual output is disabled/re-enabled. QA now disables the remaining virtual
head and logs out/in to retire that backend. Early cleanup clicks used the wrong
coordinates because QEMU absolute input spans all virtual heads; the corrected
single-output cleanup completed. A battery-test runner initially passed a test
flag to `cat`; correcting that QA argument allowed the real service test to run.

These eight unsigned packages form a local development checkpoint only. The
recovery package still embeds six established components, not the two native
add-ons; it is not a native migration or signed OTA bundle. Full native ISO/OTA,
physical hardware, PIN, accessibility and settings parity remain open.

### Local alpha11 keyboard, desktop power and Home checkpoint — December 8

Alpha10 is frozen. The installed VM initially matched its artifact record.
Home controls changed real Wayland typing: physical `y/z` produced `z/y`
with German and `y/z` after choosing English (US). The US international variant
composed apostrophe plus `e` into `é`. Original input preferences were restored
and the alpha10 preservation fixture matched. Real GTK/GSettings tests preserve
secondary XKB sources, non-XKB methods, options and unknown saved definitions.

Initial tests exposed a GTK segmentation fault from replacing a combo model
inside its selection notification; updates now coalesce to an idle callback and
unchanged models are retained. The crashed QA client's temporary input sources
were restored from the pre-existing alpha10 preservation record, and the outer
test runner now restores settings even if its client crashes. Search initially
accepted text without filtering until an explicit string-property expression
was added. The unfiltered test selected the catalog's unusable custom entry;
the original settings were restored and choices now require an installed
symbols file. This VM offers 98 layouts and 589 layout/variant choices.

The GNOME-removal request is recorded in `NATIVE-GNOME-RETIREMENT.md`. A real APT
simulation showed that current dependencies would also remove Home, the native
session and GDM. Nothing was uninstalled; dependency separation, replacement
login and native everyday settings remain gates before retiring the fallback.
No optimization improvement is claimed from this audit.

The actual alpha10-to-alpha11 APT upgrade passed. The later battery and Home
status-loading corrections were rebuilt and reinstalled with dpkg; the final
eight packages then passed a Secure Boot restart and actual password login.
Artifact inspection compares source payloads, identity/version, six nested
recovery components, delivered START-HERE instructions and prohibited QA/private
content. The final native package is
`3e3775551fcb911269018cfc8861c1f39bcc7bcafb4adf6669b5f9f691022533`;
the recovery package is
`b831ca93a6ab3897690b84f2f80db06ead58b275a919bb68d886c1d140c08753`.
These remain unsigned local development packages, not a signed native OTA.

The final native payload passed the layout sequence again through Home's real
UI, including German-selected PAM lock/unlock, US typing and US-international
dead-key composition. The password used for that QA lock test has the same
characters in US/German; it does not establish acceptance for every password
layout. Secondary/unknown-source retention, external changes, cleanup, repeat
controls and unusual saved repeat values passed real GTK/GSettings regressions.
A fixed cold-launch delay initially clicked before Home was ready; waiting for
its actual compositor window corrected the QA runner, not the product.

On this desktop VM, the final Shelf omits the battery icon and percentage.
Home's Power dialog omits its battery icon and percentage option, while keeping
power modes and screen-lock navigation. Real UPower loss was induced with a
temporary runtime mask; unavailable status remained visible and recovery
removed the battery-only controls again. UPower was unmasked/restarted afterward
and its original D-Bus-activated, disabled unit-file policy was retained.
Known-state widget tests also cover a 55% laptop battery and the user's explicit
percentage preference. They are not physical battery tests. Saved preferences
match the pre-upgrade fixture after all absence/failure/recovery tests.
The actual Control Center gear opened Home, and Home search opened its native
Power dialog. No separate Settings application was added.

Home profiling identified synchronous installed-version/status subprocess reads
when opening the Updates page. The final code performs those two local reads in
a bounded worker, with five-second command deadlines and main-loop UI updates.
Opening the page neither checks a feed nor enables an install/restart action.
Real local metadata and missing-helper checks passed. Controlled slow-read
fixtures confirmed GTK remains responsive and old completion text cannot replace
a newer source/action status. An actual subprocess timeout was exercised.

The real integrated Home button then checked the unchanged signed public HTTPS
text feed anonymously. It reported up to date, with no candidate, install or
cancel action. No GitHub API, package installation or restart was used. The
existing controlled-backend GTK tests separately covered newer/prepared,
cancelled, failure, package review/pagination/install and close-guard states.
Those fixtures do not establish a new end-to-end signed prepare/restart or APT
maintenance result. A native migration bundle is still absent; the recovery
package embeds six established components, not the two optional native add-ons.

Three alternating old/new implementation runs in the same software-rendered VM
measured update-page construction at 42.10/40.62/42.62 ms before and
5.06/5.86/5.39 ms after (medians **42.10 ms / 5.39 ms**). Modules were preloaded in
both variants, so this isolates local metadata blocking, not first-import cost.
Other GTK dispatch gaps remained around 82–88 ms; no across-the-board animation
or performance improvement is claimed. The initial full profiling pass measured
119.25 ms for first update-page construction, including imports. Its three-second
post-navigation CPU sample includes transition activity and is not settled idle.

The final installed system completed native → GNOME → native password logins.
GNOME's real Home startup/update widgets passed the same local/slow-read tests;
its installed panel inventory and Home row/search/no-results routing covered
23 panels and 27 entries. That routing test captures launch arguments and does
not exercise every hardware setting. The actual Shelf Home icon opened Home.
Returning to native retained the complete data/account/preferences fixture
without restoring or deleting any notification registrations in this round trip.

Three ten-second samples after a fresh native login observed 432.12–439.06 MiB
account PSS and 0–0.10% of one CPU core. Early GNOME login samples were still
busy (983.94–1116.15 MiB, 13.76–69.87%); the process record identifies substantial
GNOME Software startup work. Later GNOME samples after Home was closed were
940.97–944.50 MiB and 3.39/0.10/0.20%. Both use the same four-vCPU, 6 GiB,
software-rendered VM and user settings, but service activation/history and
feature coverage differ. Native still lacks several settings/input/accessibility
features, and GNOME retains its original application manager. These are resource
observations, not an equivalent-feature production comparison or a hardware
performance/battery claim. No background services were killed to lower a score.

A separate thirty-second measurement with the actual native Home overview open
observed 691.28–691.91 MiB account PSS after the earlier workflows. Home itself
used about 134.7–135.4 MiB PSS and accumulated only one CPU tick across the last
twenty seconds. Account CPU fell from 4.69% in the first interval to 0/0.10% in
the next two. Home was visibly reviewed and closed, and exact preferences/data
still matched. This distinguishes settled use from the short profiling sample.

After the fallback round trip, final native checks passed real PAM lock/unlock,
compositor/surface/protocol/private-IPC smoke, notification delivery/dismissal,
all eight installed identities and native/Home/updater payload hashes. Personal
files, notes, account/password hashes, desktop preferences, network profile
files, persistent user/system service policy, EFI files and Boot variables match
their pre-upgrade records. Secure Boot and kernel lockdown remain enabled.
No Python traceback appeared in the current user journal. No GNOME Shell,
GNOME Control Center or temporary QA client remains in the native user session.

Final local artifact/evidence checksums are retained beside this checkout in
`artifacts/2.2.0~alpha11` and `evidence/2.2.0~alpha11`; the checkpoint records the
source commit. Older alpha2–10 packages remain immutable. Nothing was published,
and the existing public source releases and both feeds remain unchanged.
Full native Home parity, input-method composition, custom shortcuts, branded
lock/PIN, sandboxed screen sharing, Qt sandbox appearance, accessibility,
physical battery/touchpad/GPU/multi-monitor/suspend tests and native ISO/fresh
installation/signed-OTA migration acceptance remain open. GNOME removal is
authorized only after those replacement requirements are satisfied.

### Local alpha10 Flatpak checkpoint — December 8

Alpha9 is frozen. The resumed installed VM still matched its package/runtime,
data and EFI records, with Secure Boot enabled. Flatpak 1.16.6 was installed but
no user/system remotes existed. Alpha10 configures removable Flathub metadata as
a Debian conffile. Real isolated offline registration, signature/key presence,
custom URL/disabled-state preservation, removal and additional-source tests passed.
A vendor-directory precedence test failed: this installed Flatpak implementation
lets /usr metadata overwrite /etc metadata on first registration, despite the
documented opposite precedence. Using only the /etc conffile avoids that conflict.

The actual alpha9-to-alpha10 APT upgrade passed. Three real native-package dpkg
reinstalls preserved an edited conffile, an explicitly deleted conffile and an
explicitly removed system Flathub remote. QA restored the exact official bytes
and explicitly re-added Flathub afterward. The final launcher/docs package was
rebuilt, reinstalled and rebooted; all eight installed identities and native/Home
file hashes match the inspected artifacts. Final native package SHA256:
`de58c713d8275a02b9b0a9481e7cfd6ed4cae443b621efa94bc783ab72b377a6`.
The delivered application guide records provenance, repository removal and
restoration, additional remotes and separate Flatpak updates. Home's actual
package-update page visibly carries the new store-independent instructions.
No update-check/prepare/cancel/restart logic changed or new signed OTA was tested.

Real Flathub installation fetched Text Editor **51.0**, commit
`8effd3457368016ed2bcb2a7b7c5058938c7ad949050d282c4337951a91941a4`,
and GNOME Platform 51. The install journal records summary and commit GPG
verification over TLS. Application metadata reports GPL-3.0-or-later; neither
this app nor its runtime is bundled in SaffronCore's development packages.
The App Library discovered its desktop entry without logging out. Its first
launch incorrectly started Debian's same-ID editor through stale D-Bus service
discovery. Both processes already had the correct Flatpak export search paths;
a QA-only bus reload resolved it. The final native launcher uses the selected
Flatpak entry's unchanged Exec through GIO, with D-Bus activation disabled only
in an in-memory copy. Ordinary app activation and existing-window focus remain.

On the final installed package, QA reproduced stale service discovery by
temporarily moving the sole exported QA service directory, reloading the actual
bus and restoring the directory. Ordinary GIO again launched Debian's editor.
After closing it, the real App Library launched the Flatpak with no second bus
reload. `flatpak ps` confirmed the sandbox and no Debian editor process. A real
GIO subprocess test also preserved arguments/paths containing spaces, left the
desktop file and source object unchanged, and rejected an entry over 1 MiB.
The first UI attempt missed a repositioned tile; later stale-state QA initially
checked process exit too soon after closing its window. Both were corrected QA
timing/target issues, distinct from the reproduced D-Bus integration bug.

Text Editor's upstream default includes host-filesystem access. QA explicitly
removed that and both GVFS filesystem grants for this app before testing; no
permission weakening ships. Direct access to the fixture was denied. The real
GTK portal chooser then granted just the selected test document; the app read,
edited and saved it, with exact bytes checked from the host. Revoking that grant
and repeating selection/save against the final installed package passed. Cancel
added no document permissions. The initial save assertion expected the cursor
after a final newline, whereas the editor inserts before it; the QA expectation
was corrected without a product change.

The running sandbox followed live dark/light changes, visually inspected and
confirmed by Settings portal values 1/2 from inside the sandbox. Both were
repeated on final bytes and original preferences restored. A real sandbox
Notification portal call produced the desktop banner; its RemoveNotification
call succeeded. QA removed that notification, document grant, test file and
temporary permission override and restored the checked service directory. The
editor/runtime remain only in the disposable VM for later tests. Native Home
launch/search and the updated package page were inspected afterward.

Final Secure Boot restart and password login, PAM lock/unlock, native smoke,
ordinary notification/dismissal, data/account/password-hash/preferences, saved
network-profile files, persistent service policy and all EFI files/boot variables
passed. No Python traceback appeared in the current user journal. Alpha2–9
remain frozen. GNOME fallback selection was not repeated this stage; alpha9's
actual round trip is historical evidence. The fallback entry remains installed.

Three 10-second idle samples after the app/portal/Home workflows measured
**653.66–653.68 MiB account PSS**, **0–0.10% of one core**, and
**960.31–963.43 MiB whole-guest memory excluding available memory**. This includes
the activated portal/Flatpak services after use and is not a matched fresh-login
GNOME comparison or a steady-state memory bound. No performance improvement is
claimed. Systemd reported 10.688 seconds kernel-plus-userspace startup for this
VM boot; that excludes firmware, time at the greeter and user-login latency.

This stage covers one actual GTK Flatpak, file selection/save/cancel, appearance
and notification delivery. Sandboxed screen sharing, Qt sandbox appearance,
permission-management UI and a native image without a mandated store remain
open. The existing GNOME fallback image still contains its application manager.
No native ISO, fresh installation, signed native OTA or physical-laptop release
acceptance was completed. Broader native Home parity, branded lock/PIN,
accessibility, multi-monitor and physical performance/security gates remain.

### Local alpha9 typing-controls checkpoint — December 6

Eight local packages passed source/payload, version, nested recovery-content and
delivered-instruction checks. An actual alpha8-to-alpha9 APT upgrade passed;
the final search/header correction was rebuilt and reinstalled. The final native
package SHA256 is
`d728e047a502321403123dc20cd8852fec66819368019670b2226041df441fbe`,
and Home is `51f3b54e3bcdf739cfbf0cd855fc4014d1e813f2478855b81a98213d70ae8450`.
Alpha2–8 remain frozen. This is unsigned local development, not a public ISO/OTA.

Home's Keyboard dialog controls repeat enablement, delay and interval. The actual
UI changed saved preferences and the running compositor's typing behavior. In a
temporary real GTK Wayland client, a 1.2-second QEMU key hold produced **1**
character with repeat disabled, **23** at 250 ms delay/40 ms interval, and **5**
at 800 ms delay/100 ms interval. These are observations of a synthetic key held in
the VM, not input-latency or physical keyboard benchmarks. The temporary client
only counts text in its own entry and exits; no capture helper ships or remains
running. Home's own typing field was also inspected with real entered text.

A real GTK dialog test preserved pre-existing 4000 ms delay/1250 ms interval
values on open, followed external changes, disabled timing controls when repeat
was off, and cleared handlers and test text on close. Original preference values
were restored after every test. Light/dark views and the scrolled shortcut list
were reviewed. An unescaped ampersand initially hid a group title; the final
header uses plain text. Early clipboard-based QA could not reliably read an
unfocused Wayland clipboard and then encountered mixed diagnostic output; it was
replaced with the focused synthetic-entry client, without a product workaround
or clipboard permission change.

The actual search path initially chose Bluetooth for “keyboard”, because its
description mentions keyboards. Exact/prefix/title matches now take priority,
and Enter synchronously filters the current query. Against final packages,
search → Enter opened the native Keyboard dialog. Native → GNOME → native
password logins passed; in GNOME, that same Home search visibly opened the
existing GNOME Keyboard panel. The separate 27-entry/23-panel directory test
checks GTK row activation, search/no-results and routing with intercepted launch
calls; it is not full hardware-panel acceptance. Layout/custom shortcut editing
and broader accessibility remain unported in the native dialog.

The GNOME visit appended Home to its notification-application registry. The
strict preservation fixture initially rejected that runtime metadata change.
Its exact diff is retained; only the QA-added child and desktop ID were restored
to the fixture, after checking they contained no user policy. Personal files,
Notes, account/password hashes, explicit preferences and ordinary Wayfire
configuration then matched. This is distinct from the initial upgrade's already
passing preservation check. No baseline was silently replaced.

After a final clean Secure Boot restart and password login, all eight installed
identities and native/Home hashes matched. Data/accounts/preferences, saved
network profiles, persistent service configuration, every EFI file and Boot
variable were preserved. Final native smoke, PAM lock/unlock and ordinary
notification display/dismissal passed, with no Python traceback in the clean
boot's user journal. The broader alpha7 service-failure/security matrix and
alpha8 battery-loss sequence are historical, not newly repeated here.

Evidence: `artifact-inspection-2.2.0~alpha9.json`, `native-alpha9-*`, and the
snapshot `../evidence/2.2.0~alpha9/`. The development journal retains earlier
attempts; the clean-boot journal is separate. No comparative desktop performance
claim is made. Full native Home coverage, physical hardware, pre-supervisor
startup recovery, accessibility, sandboxed apps, native lock/PIN and production
release gates remain open. Public 2.1 and both feeds are unchanged. The recovery
bundle contains the six established components, not both optional native add-ons.

### Local alpha8 battery-status checkpoint — December 6

Eight local packages passed source/payload, version, nested recovery-content and
delivered-instruction checks. The actual alpha7-to-alpha8 APT upgrade passed;
the native package was then rebuilt/reinstalled for the contrast and service
recovery corrections below. Its final SHA256 is
`bc5f547c1a7a0d81eec57ca466ec39bfcf5e2f49a6087bb4493ee1f129af3f48`.
After a clean Secure Boot restart and real password login, all eight installed
identities and native/Home runtime hashes matched. Personal files, Notes,
account/password hashes, explicit preferences, ordinary Wayfire configuration,
saved network profiles, persistent user-service policy, all EFI files and Boot
variables remained unchanged. Alpha2–7 remain frozen.

The shared battery model distinguishes unavailable readings from an actual
UPower report of no battery; neither implies AC power. Missing/non-finite charge
values cannot become a fabricated percentage or formatter exception. Installed
formatter/service discovery and the known-state Shelf preference test passed.
The latter deliberately supplies widget state and does not certify a physical
battery. The real VM has no battery, and accurately reports that limitation.

The actual Control Center followed real UPower disappearance and return without
Refresh. Home's actual controls selected Power Saver and Balanced, changed the
battery-percentage preference, and restored both original values. Initial visual
inspection found faint status text; the existing native-dialog contrast scope
corrected it. A second visible test found Home remained unavailable after Refresh
while UPower was disabled. The original QA summary checked profile/preference
restoration but missed that stale status; its premature PASS was corrected and
the failed screenshot retained.

Failed automatic service activation had prevented proxy construction. A single
passive fallback now retains the owner watch without idle polling or an extra
daemon. A real service test observes both an existing model and a model created
while activation is blocked; both recover on the actual service's return and
close their handlers cleanly. The installed Home recovery sequence was repeated:
unavailable → Refresh while unavailable → restored service. Reviewed screenshots
show the same open dialog recovering automatically with readable status text.
The temporary runtime mask was removed. The first model-test orchestration had
waited synchronously for the observer, preventing the external service change;
using systemd-run's nonblocking start fixed that QA error.

On the final clean boot, native smoke, PAM lock/password unlock, ordinary
notification display/dismissal and real service discovery passed. The user journal
had no Python traceback. The broader alpha7 notification failure/recovery and
GNOME handoff matrix is historical evidence, not newly repeated alpha8 coverage.
No comparative performance or physical charging/discharge/hotplug claim is made.

Evidence includes `artifact-inspection-2.2.0~alpha8.json`, `native-alpha8-*`,
`native-services-alpha8.txt`, `native-battery-preference-alpha8.txt` and the
snapshot `../evidence/2.2.0~alpha8/`. Earlier failure/contrast images are explicitly
named. This is unsigned local development: no native ISO or signed OTA was
published, and public 2.1/feeds remain unchanged. Native settings parity,
physical hardware, pre-supervisor startup recovery, accessibility, sandboxed
application acceptance, native lock/PIN and production release gates remain open.
The recovery bundle still contains six established components, not both optional
native add-ons; it is not a native migration bundle.

### Local alpha7 notification lifecycle checkpoint — December 6

Eight local packages passed source/payload, version, recovery-content and
delivered-instruction checks. The actual alpha6-to-alpha7 APT upgrade passed.
The registration correction below was then rebuilt/reinstalled. The final native
package has SHA256
`883bb260926e5a832e5915b8a01f99ead368b2a9bfb760f0e99062f8068e1a0e`.
All eight installed identities and runtime/Home hashes matched after a fresh
Secure Boot restart and password login. Personal files, Notes, account/password
hashes, explicit desktop preferences, ordinary Wayfire configuration, saved
network profiles, all EFI files and Boot variables remained unchanged. Alpha2–6
remain frozen. This is unsigned local development, not an ISO or signed OTA.

Alpha6's competing manual and systemd notification startup paths now have one
session-owned service. Actual native login produced exactly one mako process;
its PID matched both the systemd MainPID and the notification bus owner. The
Debian unit was inactive, while its enabled state, original unit file and the
persistent user-service configuration remained unchanged. Reload retained
the daemon PID. Real temporary user-service tests passed readiness, independent
observers, manager reexecution, service-stop callbacks and inactive rejection.
The real native desktop remained running across that manager reexecution.
Readiness checks accepted the actual daemon owner, rejected another process and
missing MAINPID, and timed out on a separate empty bus in about five seconds.
The readiness helper and temporary observer services did not remain running.

The initial observer incorrectly treated manager reexecution as a failure; the
bounded reconnection window then exposed systemd's preserved subscription. The
final implementation accepts only its precise AlreadySubscribed response.
Staged units initially reserved the same BusName twice; Type=exec plus a
short-lived owner check corrected that. Final staged unit verification produced
no warnings. These early failures remain in the evidence.

An injected daemon death terminated the native session and its owned agents.
The first masked-service startup test displayed a greeter but subsequent password
input did not work: GDM had never received session registration. Moving that
handoff to the confirmed compositor startup fixed the tested case. Against the
final package, both daemon death and an unavailable required service returned
to a usable greeter, followed by successful password logins **without restarting
GDM or rebooting**. The temporary runtime mask was removed. Failure before the
compositor/supervisor runs is a separate, still-open recovery gate.

The final native → GNOME → native handoff passed. Native units stopped in GNOME,
whose actual notification helper owned the bus name and displayed a notification.
An early QA assertion expected the owner process to be named gnome-shell; the
installed GNOME 48 implementation uses its separate gjs notification helper.
Debian's pre-existing enabled mako unit still loses the name in GNOME and logs a
failure there; this checkpoint does not change its persistent enablement or claim
to fix that fallback configuration. Actual native startup outside a graphical
login refused before changing the shared activation environment or daemon PID.
Concurrent physical seats remain untested.

After a final clean restart, visible Mark done/Open actions reached the sending
application; dismissal, scrolling and recent history worked. The action test
temporarily used mako's existing quiet mode to prevent banners intercepting menu
clicks, then restored the original modes. A separate ordinary banner/dismissal
passed. Real Focus expiry, explicit banner choices and preservation of unrelated
modes passed. Home opened its native Ethernet page and closed its client cleanly.
Normal PAM lock/password unlock and the installed native smoke check passed;
the final user journal contained no Python traceback.

A 30-second sample after those checks measured 507.34–515.89 MiB account PSS,
815.18–831.08 MiB guest memory used excluding available memory, and 0–0.1% of one
CPU core. Memory rose during this short sample; it is not a steady-state bound,
feature-equivalent GNOME comparison or physical performance claim. The earlier
THP observations remain relevant and no new memory-policy tweak is shipped.
See `native-alpha7-idle.json` and `native-alpha7-idle-processes.txt`.

Evidence includes `artifact-inspection-2.2.0~alpha7.json`, `native-alpha7-*.txt`,
the failure/recovery and visible screenshots, `native-notification-*-alpha7.txt`,
`native-session-service-alpha7.txt`, `native-focus-alpha7.txt`,
`native-daemon-audit-initial.txt`, `native-session-service-development{,-failed}.txt`,
`native-notification-readiness-development.txt` and
`native-notification-unit-verify{,-before-fix}.txt`. The
`before-registration-fix` artifacts record superseded development results.
The final snapshot is `../evidence/2.2.0~alpha7/`.

This checkpoint retains the prototype's session-ending policy on required-daemon
failure; seamless daemon restart/history recovery is not implemented. Full native
Home settings, physical hardware, acceleration/gesture/battery/suspend acceptance,
sandboxed application coverage, native lock styling/PINs and production ISO/OTA
gates remain open. The unchanged compositor lock-failure matrix has historical
evidence and was not repeated in full here. The recovery bundle still contains
six established components, not both optional native packages.

### Local alpha6 Ethernet checkpoint — December 6

Eight local packages passed source/payload, version, nested recovery-content and
delivered-instruction checks. The actual alpha5-to-alpha6 APT upgrade passed;
contrast, advanced-editor and profile-event corrections were then rebuilt and
reinstalled. The final native package is identified by SHA256
`92e8027f19e8492040c25e3ee491dfdf74eafea3cbfe66ed6c858aae4f06a379`.
The final package set passed a Secure Boot restart and native password login.
All eight installed identities and runtime hashes, now including Home's CSS,
match the inspected artifacts. Personal files, Notes, account/password hashes,
explicit desktop preferences, ordinary Wayfire configuration, saved network
profile files, all EFI files and Boot variables remained unchanged. Alpha2–5
remain frozen. This is unsigned local development, not an ISO or signed OTA.

Home's actual Network & VPN entry displayed the VM's Ethernet connection, IP
addresses, gateway and DNS. Cancel left the link connected; confirmed Disconnect
changed the real device state and removed addresses; Connect restored its saved
profile. Independent nmcli observations and profile-file hashes confirmed those
actions without rewriting saved settings. A real active-session test also
rejected stale confirmation IDs and concurrent requests, tracked activation to
completion and disconnected its model callbacks on close.

Stopping the actual NetworkManager service showed an unavailable state and
disabled controls. Refresh remained usable. After restoring the service, the
same open dialog recovered from service signals. Runtime masks were removed.
Temporary profile creation/removal updated the list, but the first rename test
exposed stale names. The corrected profile-change subscription passed a real
temporary-profile lifecycle test, plus visible keyboard selection, live rename,
removal and reconnection to the original profile. All QA profiles were removed.

Visible checks found faint text caused by combined Home/libadwaita dimming; the
scoped correction is readable in light and dark appearances, with the original
preference restored. The first advanced link failed because GNOME Control Center
rejects this native desktop. The final link opens the existing portable
NetworkManager connection editor. Opening the saved profile and its IPv4 page,
then Cancel/close, returned to Home without changing profile files. This editor
is a transitional dependency, not a native VPN/enterprise-authentication port.

Closing/reopening the dialog worked; Escape and Home close cleaned up its
client. A fresh 30-second sample with the final Network dialog idle measured
Home PSS 191.99–192.81 MiB. Its recorded CPU counters were 275, 276 and 276 ticks.
These software-rendered VM observations are not a comparison with GNOME or a
physical-hardware performance claim. GNOME password login and Home's existing
Network panel still worked; returning to native preserved data and runtime
hashes. After the final restart, normal PAM lock/password unlock, native session
smoke checks and a visible standard notification/dismissal passed. The first
notification QA command used an absent `notify-send` binary; the corrected check
used the standard D-Bus interface without adding a package. The final user
journal contained no Python traceback.

Evidence: `artifact-inspection-2.2.0~alpha6.json`, `native-alpha6-*-upgrade.txt`,
`native-alpha6-{after-login,final}-*.txt`, `native-network-alpha6-active.txt`,
`native-network-alpha6-{ui-actions,service-recovery,profiles,profile-ui,editor-cancel}.txt`,
`native-network-alpha6-home-idle.json` and their visible screenshots. The
`before-contrast-fix`, `before-advanced-fix` and `profiles-failed` files retain
earlier failed attempts. The final snapshot is `../evidence/2.2.0~alpha6/`.

Wi-Fi setup, full native connection editing, VPN/enterprise authentication,
physical Ethernet/hotplug, multiple physical adapters and accessibility remain
open. Unported GNOME device panels require the GNOME login fallback. An earlier
boot diagnostic also logged a duplicate `mako.service` start failing while the
manually supervised daemon worked; its cause/lifecycle remains a follow-up.
The unchanged compositor lock failure matrix has historical evidence and was
not repeated in full here. No native production release gates are certified.

### Follow-up alpha5 memory diagnosis — December 6

A temporary wrapper inside the disposable VM sampled allocator counters,
`smaps_rollup`, GTK windows and the bounded wallpaper cache. It was not shipped.
With the guest's existing `transparent_hugepage=always` policy, a 335-second
fresh-login run measured shell PSS 181.45 -> 219.36 MiB (range 181.00–223.37),
while live malloc allocations stayed 186.33–186.80 MiB. Anonymous huge pages
increased from 8 to 116 MiB. Three normal lock/password-unlock cycles passed.

A separate 345-second fresh-login diagnostic disabled THP for just that process
using `PR_SET_THP_DISABLE`. PSS remained within 180.23–185.30 MiB, with no anonymous
huge pages; live malloc allocations ranged 188.31–192.49 MiB. Three lock/unlock
cycles passed again. Both runs kept four GTK windows and one 3,686,400-byte
wallpaper-cache entry. The second run reported `GskGLRenderer`. Separate actual
SVG metadata/decode/release probes used about 21–24 MiB PSS and did not reproduce
the shell's larger native heap by themselves.

This supports THP promotion as a substantial contributor to the observed PSS
rise, not proof that all of the earlier ~100 MiB difference has been explained,
nor proof of absence of leaks under other workloads. These are short, sequential
software-rendered VM runs, not physical-hardware or production performance claims.
See the [kernel's THP controls](https://docs.kernel.org/admin-guide/mm/transhuge.html#process-thp-controls)
for the diagnostic mechanism. No THP policy, renderer override or periodic
allocator trimming was added to the product. The guest's global policy remained
unchanged, and no explicit malloc trim was used.

The QA launcher was then restored; normal native password login, all eight
alpha5 identities/runtime hashes, data/preferences/accounts and EFI/Boot checks
passed again. No diagnostic process remained. Evidence outside the immutable
alpha5 snapshot: `native-memory-comparison.json`, `native-memory-probe-{5208,6121}.jsonl`,
`native-memory-thp-policy.txt`, `native-memory-svg-*.jsonl` and
`native-memory-restored-{installed,data,boot}.txt`.

### Local alpha5 appearance and session-lifecycle checkpoint — December 6

Eight local packages passed source/payload, version, nested recovery-content and
delivered-instruction checks. The initial alpha4-to-alpha5 APT upgrade passed.
The calendar, preference and portal-lifecycle corrections were then rebuilt and
reinstalled before the final checks. The final native package is identified by
SHA256 `bee4f80346386185076977ba7461cc2760388ad1383b9443bbb0e7b55586ca76`.
After the corrected Secure Boot restart and password login, all eight installed
identities, native files (including portal configuration/service units) and Home
hashes matched the local artifacts. The pre-upgrade files, accounts, Notes,
explicit preferences and EFI/Boot hashes still matched. Alpha2–4 remain frozen.

The native Settings adapter now exposes the saved accent through the public
portal. Real tests covered all nine colors in live libadwaita, preservation of
GTK's settings namespaces, filters, unknown-key errors, the input-size limit and
live font, contrast, reduced-motion and light/dark preferences. Terminating the
backend was followed by successful automatic reactivation and live change
signals. The first test used an incorrect Python enum-method invocation; the
corrected test calls the installed public class API.

Actual Home controls changed the accent, Night/Orbit appearances, animation
preference, clock format, date, weekday and calendar-week numbers. The first
calendar screenshot had dark text on its dark surface; the final scoped style
has readable text in light mode. Home also previously wrote a reset preference
back as an explicit default. The corrected switch/choice bindings passed resets
while Home remained open, including exact preservation afterward. GNOME-only
blur, extension management and broad appearance reset remain in the GNOME
fallback rather than being presented as working native controls.

The first native-to-GNOME transition exposed a stale portal frontend still using
the native environment. Native startup now owns a desktop-specific systemd
target bound to `graphical-session.target`, and shutdown closes graphical
services only after checking logind for other same-user graphical sessions.
The first lifecycle implementation tried to start the passive graphical target
directly; systemd rejected it and the session returned to sign-in. That failed
run is retained. The corrected native target passed a fresh boot and login.

The final native → GNOME → native sequence started a new correctly configured
portal frontend each time. Home retained GNOME's appearance controls and the
saved accent in the fallback. GNOME's actual screen-sharing consent and Cancel
returned a denial without a stream. After returning to native, file selection,
screen-sharing Cancel and receipt of an explicitly granted PipeWire frame all
passed again. No global portal configuration was replaced. A real second
same-user PAM session marked Wayland and a process outside a graphical login
both exercised the guards without changing the portal process or service state;
the temporary PAM session was stopped. This is not a two-seat physical test.

Evidence includes `native-appearance-alpha5-tests.json`,
`native-appearance-alpha5-{calendar,night,purple-date,restored}.png`,
`native-appearance-alpha5-reset-while-open.txt`, `native-alpha5-final-upgrade.txt`,
`native-alpha5-lifecycle-{installed,data,boot}.txt`,
`native-alpha5-{gnome-portal,lifecycle-portal-native}.json`,
`native-alpha5-gnome-sharing-cancel.json`, `native-portal-alpha5-*.json` and
`native-portal-lifecycle-alpha5-*.txt`. The `before-fix` calendar/portal files and
early lifecycle journal record failed development attempts. Alpha5 files were
updated during development; only its final evidence snapshot is immutable.

This remains unsigned local development, with no native ISO, OTA or release
publication. The recovery bundle still contains the six established components,
not the two optional native packages. Full Qt/GTK3 theming, real sandboxed
Flatpak apps, native glass, physical graphics/battery/suspend, concurrent
multi-seat routing and complete settings/accessibility parity remain open.
The unchanged compositor lock failure matrix has historical evidence; it was
not repeated in full for this appearance checkpoint.

A 30-second post-handoff idle sample measured 537.02–543.51 MiB account PSS,
901.32–908.45 MiB whole-guest used memory excluding available memory, and 0–0.1%
of one CPU core. XWayland accounts for most of that memory variation; this is
not a confirmed steady-state or feature-equivalent performance improvement.
The new Gio-only Settings service remained at 14,294 KiB PSS with unchanged CPU
ticks across all three samples (`native-alpha5-idle.json`). Normal native PAM
lock/password unlock and the real native-session smoke check also passed after
the final handoff (`native-alpha5-{lock,unlocked}.png`, `native-alpha5-smoke.json`).
The follow-up sample after those checks recorded 637.51–641.18 MiB account PSS
and 0–0.1% CPU. The shell's PSS was roughly 100,004 KiB higher than in the previous
sample, while the settings service remained near 14,291 KiB with unchanged CPU
ticks (`native-alpha5-idle-followup.json`). Retention versus continued growth,
and whether this is a new regression, remain unresolved. This memory behavior
is the next performance investigation, not an accepted performance result.

### Local alpha4 power-settings checkpoint — December 6

Eight rebuilt packages in `../artifacts/2.2.0~alpha4/` passed the source/payload,
identity, nested recovery-content and delivered-instruction checks. The actual
alpha3-to-alpha4 APT upgrade and Secure Boot restart/password login passed.
Installed hashes matched the artifacts. Preservation now includes explicit
`/org/gnome/desktop/` settings and the ordinary Wayfire configuration when present,
alongside the existing files, Notes, accounts, SaffronCore preferences and EFI/Boot
checks. Both earlier frozen artifact directories retain matching checksums.

Home's actual Power & battery dialog changed Power Saver/Balanced, saved and
restored the battery-percentage preference, displayed unavailable services, and
recovered with Refresh. The test temporarily masked/stopped UPower and power
profiles only inside the disposable VM; both runtime masks were removed and the
services/preferences restored. Error text in the final dialog is understandable
without D-Bus identifiers. Its Screen locking link opened the native Home page;
Lock now inhibited the compositor and the password restored the desktop.

An inactive remote test process was correctly denied by polkit. The same real
service test passed from the active desktop, including bounded latest-choice
requests. No policy exception was added. The first UI test also exposed a
selection reverting to the cached old profile while its change was pending.
The final guard passed in both installed Home and Control Center. A known-state
widget regression verifies the Shelf percentage preference; physical battery
readings, power savings and touchpad behavior remain untested.

Sound's actual Home entry, output/input sliders and mute still worked after its
dialog routing was shared with Power. Native locking labels now describe locking
rather than claiming display power-off; unported lock styling, event sounds and
lock-screen notification switches are retained only in the GNOME fallback.
Display power management, suspend policy and complete native settings remain
unfinished. No idle-performance improvement is claimed for this checkpoint.

Evidence: `artifact-inspection-2.2.0~alpha4.json`, `native-alpha4-upgrade.txt`,
`native-alpha4-after-login-{installed,data,boot,health}.txt`,
`native-home-power-alpha4-checks.txt`, `native-controls-power-alpha4.txt`,
`native-{power,battery-preference,services}-alpha4.txt`,
`native-home-sound-alpha4-volume.json`, `native-alpha4-user-journal.txt` and their
screenshots. Unversioned Sound screenshots/volume results were refreshed during
this regression and now describe alpha4; do not treat them as immutable alpha3
evidence. Subsequent runs use versioned names. The alpha4 evidence snapshot is
`../evidence/2.2.0~alpha4/`, with its own checksum manifest.

Actual logout and password login into GNOME succeeded. Home's Sound and Power
entries opened GNOME's corresponding panels, and the existing GNOME lock/settings
page remained available. Returning through GDM to Native succeeded; installed
hashes, expanded preferences/data and EFI/Boot checks still matched
(`native-alpha4-gnome-fallback.txt`, `native-alpha4-after-fallback-*.txt`). Native
Home still uses a blue accent while GNOME honors the saved orange preference;
appearance/portal integration is a follow-up, not certified parity. Neither this
fallback check nor the local package checkpoint certifies a signed OTA or ISO.

### Frozen local alpha3 checkpoint — December 6

All eight packages in `../artifacts/2.2.0~alpha3/` passed source/payload identity,
embedded recovery-package and delivered-instruction checks. An actual APT upgrade
from alpha2 completed without removals. After Secure Boot restart and password
login, the eight installed identities and native/Home/compositor hashes matched
the artifacts. Personal files, Notes, account/password hashes, explicit desktop
preferences, all EFI files and Boot variables matched the pre-upgrade snapshot.
The frozen alpha2 directory remains intact.

The installed native Sound dialog lives inside Home. Actual user input exercised
output/input sliders, both mute switches, default-output selection, keyboard
device selection, Refresh, close/reopen and a 640-pixel tiled Home window. Service
stop/start showed disabled controls and a visible error, then recovered without
opening GNOME Settings. An early QA wheel injection landed on the input slider
instead of the page; it changed that volume as expected. The corrected scrolling
test targeted the page margin, and the original level was restored.

Real PipeWire/PulseAudio tests also covered discovery/removal, channel-balance
preservation, stale-action rejection during disconnection and successful changes
after reconnecting. They restore the original routing, channel levels and mute
state and unload their disposable virtual device. The shared command adapter
passed real-process byte/concurrency/time limits, cancellation and child reaping.
Control Center's Super+S, Tab, mute/volume, Escape and toggle-close paths passed;
disable-while-typing preferences reached both states in the live compositor.
No Python traceback was found in the current native/Home user journal.

Evidence: `artifact-inspection-2.2.0~alpha3.json`, `native-alpha3-upgrade.txt`,
`native-alpha3-after-login-{installed,data,boot,health}.txt`,
`native-home-sound-{volume.json,resilience.txt,device-selection.txt,compact.png}`,
`native-{commands,audio,services}-alpha3.txt`, `native-controls-alpha3.txt` and
their visible screenshots. This covers virtual devices, not physical audio
quality, connectors, Bluetooth routing, a laptop battery or touchpad behavior.

A fresh 30-second idle sample after closing Home recorded 515.64–515.66 MiB
account PSS, 824.43–824.55 MiB guest memory used excluding available memory, and
0–0.2% of one CPU core (`native-alpha3-idle.json`). This is a development baseline,
not a feature-equivalent performance claim against GNOME or physical hardware.
The optional session still lacks complete settings/appearance/accessibility
parity. The local packages are unsigned; no native OTA or ISO was built, tested
or published. Alpha2's unchanged lock code has historical regression evidence;
the full lock failure matrix was not repeated for this sound-settings checkpoint.

### Frozen local alpha2 checkpoint — December 6

All eight packages were rebuilt as `2.2.0~alpha2` into
`../artifacts/2.2.0~alpha2/`, with their own `SHA256SUMS`. The source/payload audit
compared owned files, bundled compositor sources, embedded recovery component
packages and the actual delivered recovery instructions. All package identities
match; the native session now requires the updated Home adapter. No QA diagnostic
code or private key header was found in the inspected payloads.

An actual APT upgrade from the installed alpha1 set completed without removals.
Personal files, existing Notes, account/password hashes and explicit preferences
matched the new before/after snapshot. Every EFI file and Boot variable matched;
Secure Boot and integrity lockdown stayed enabled. After a reboot and password
login, installed native/Home file hashes, all three compositor module hashes and
the eight package versions matched the frozen artifacts; dpkg reported no errors.

The fresh session exercised Home's Focus/Ask actions, real mpv pause/next/previous,
notification actions/dismissal/history/timeout-retry and missing-bridge rejection.
PAM wrong-password rejection, crashed-locker recovery, no-surface and early-crash
pixel tests also passed again with the rebuilt module. Both black-screen checks
left only the 72 cursor pixels. Final screenshots were visually reviewed.

Evidence: `artifact-inspection-2.2.0~alpha2.json`, `native-alpha2-upgrade.txt`,
`native-alpha2-after-login-{installed,data,boot,health}.txt`,
`native-alpha2-final-desktop.png`, and the latest native media/notification/lock
records referenced below. This checkpoint is local and unsigned. Its recovery
package still carries the six established components, not the two native add-ons;
install all eight together for this prototype. No native OTA migration, ISO boot,
fresh install or physical-laptop acceptance was performed.

Disposable QEMU/KVM overlay of the installed 2.1.0 Testing image, 4 virtual CPUs,
6 GiB RAM, 1280 × 800 VirtIO software graphics, Debian 13, Wayfire 0.9.0-5.
Microsoft-key OVMF Secure Boot; one virtual Ethernet adapter. An Intel HDA virtual
device was added for actual volume/mute tests. No physical battery, Wi-Fi adapter,
Bluetooth device or accelerated GPU is represented by this VM.

Initial foundation tests installed only `saffroncore-native-session` over the
unchanged 2.1 applications. Later, all six existing application/system components
were built as `2.2.0~alpha1` and installed through dpkg in this VM to test the Home
performance change. The separate compositor lock module brings the total to eight
development packages, all at the same version. The personal
file fixture, existing Notes data, account/password file hashes, permissions and
explicit desktop preferences were preserved. Every EFI/Boot hash and Secure Boot
state also survived that actual package upgrade. This is not a signed OTA/recovery
workflow test. QA helpers and credentials are outside the package. Raw evidence
lives beside the checkout in `../evidence/`.

## Observed working paths

- Password login through GDM into **SaffronCore Native (Development)**. No
  GNOME Shell process runs for the native user. Original wallpaper, icons and
  preferences are reused; the GNOME session remains installed.
- Real GTK 4 Home, Notes and Ask windows; GTK 3 polkit/file chooser; Qt 6
  qpdfview forced to Wayland; X11 xclock through XWayland. Application compatibility
  is sampled, not a claim that every application works.
- Own App Library: app launch, keyboard page navigation, two-finger paging,
  Escape and outside-click dismissal. Three-finger horizontal workspace motion
  is visible halfway through a held gesture and completes on release. No GNOME
  vertical overview is used in the native session.
- Own Spaces: four real workspaces, window selection across workspaces, text and
  numeric search, Escape, outside-click dismissal and transition to Your apps.
  Wayfire's generic Expo/Scale views are no longer loaded. The Shelf remains
  visible once, and the clock respects the user's 12/24-hour setting.
- Own Control Center: actual Ethernet connection/status, output volume and mute,
  power profile changes to Power Saver and back to Balanced. UPower percentage,
  charging/time formatting covers 0%, 100% and boundary cases; a real laptop
  battery and Wi-Fi hardware are still untested.
- Logout confirmation, keyboard cancellation, completed logout to GDM, successful
  GNOME fallback login and subsequent return to the native desktop.
- Removing both optional native packages removed their session entry while
  retaining GNOME. A new GNOME password login succeeded and the data/account/
  preference snapshot matched. Reinstalling the same checksummed packages
  restored native login, matching runtime hashes and unchanged EFI/Boot/security
  state (`native-package-removal.txt`, `native-package-restore.txt`). The first
  automated restore-login attempt stayed at an empty GDM password field; the
  retry explicitly selected the visible Native entry and focused that field.
- Explicit native readiness registration with GDM is logged on a fresh boot.
  After that change, forced critical-agent exit and supervisor SIGTERM both
  cleaned up Wayfire/owned agents, returned to GDM and allowed password login
  again (`native-session-failures.txt`). The prior fixed-delay registration and
  too-short QA waits produced failed early-exit/relogin tests, retained as limits
  of the earlier build rather than successful recovery evidence.
- PAM lock rejects an incorrect password and unlocks with the correct password.
  Killing the locker leaves the compositor locked; a replacement locker can
  authenticate and restore the desktop. Super+N did not launch Notes while the
  crashed locker left the compositor locked; it did launch Notes after password
  recovery. No plaintext credential storage added.
- A real polkit password prompt authorized `pkexec id -u`; the system journal
  recorded the authenticated execution and output `0`. Restarting the audio
  compatibility service recovered event monitoring and subsequent volume state.
- File chooser portal returns the explicitly selected `/etc/os-release` URI.
  ScreenCast cancellation returns code 1 with no stream. Explicit display
  selection returns a PipeWire stream; the QA client receives a frame through
  that granted PipeWire file descriptor. The display chooser is currently the
  standard slurp selector, not a polished SaffronCore consent dialog.
- Reduced motion changes the live compositor configuration: the `animate` plugin
  is absent and workspace/swipe durations are zero. Restoring the preference
  re-enables configured motion. The user's ordinary Wayfire config is untouched.
- Private IPC directory permissions, required Wayland protocols, startup agents
  and installed GNOME fallback entry pass `tests/native-smoke.py`.
- A separate real headless Wayfire instance with the lock plugin omitted has no
  `ext_session_lock_manager_v1`. Installed startup refused that session before
  launching agents and stopped its owned compositor. The original native desktop
  remained running (`native-lock-preflight.json`). The QA instance needed an
  explicit render node; forcing software rendering with that explicit device
  crashed its Mesa initialization. Removing that incompatible QA override allowed
  the test to run. This tests refusal, not screen-lock privacy.
- Adding/removing a headless output during password lock preserved the compositor
  process, subsequent password unlock and App Library. This is a lifecycle test,
  not physical hotplug or pixel-privacy certification of that unseen output.

## Secure Boot and boot preservation

`mokutil --sb-state` reports **SecureBoot enabled**; kernel lockdown reports
`none [integrity] confidentiality`. The native package supplies no bootloader,
kernel module, firmware, EFI file, partition job or account/password-policy job.
`tests/native-boot-state.py` recorded and compared every EFI file and `Boot*`
variable around installation: all hashes and security state were unchanged.
The final comparison after the native backport installs and additional reboots
still matches. `installed-artifact-check.txt` also confirms all eight package
versions and the installed native/Home runtime hashes against the checksummed
local packages. This artifact checkpoint is unsigned development output, not an
OTA manifest or release-acceptance freeze.
The visible Home Security page reports `SecureBoot enabled`
(`native-home-secure-boot-visible.png`).

During QA, adding an HDA device at QEMU's automatic PCI address moved the virtual
disk to another PCI address, invalidating the VM's stored firmware boot path.
The resulting PXE fallback was retained as failed-test evidence. Assigning HDA
the fixed PCI address `0x1b` preserves the disk address. The failed variable store
was backed up, and a fresh Microsoft-key OVMF variable store booted the same disk
into the native session with Secure Boot enabled. This VM-only topology repair
is not an OS fix and changed no physical firmware. It is separate from the
successful before/after package-install hash comparison.

No Acer firmware, encrypted installation, physical dual boot or other machine
has been certified by these tests. The existing boot policy still applies.
The inherited VM ESP contains `fbx64.efi` and `BOOTX64.CSV` under its existing
`EFI/SaffronCore` directory. These files predate the native package and remained
unchanged; the hash test does not certify every behavior of that inherited boot
chain. Fresh-image acceptance must inspect the actual boot payload and policy
again. No EFI file was removed to make the preservation test pass.

## Home performance measurements

The old 2.1 Home source and the 2.2 candidate ran in the same native VM with the
same shared services, an unlocked visible desktop and real GTK rendering. The
test records each loaded source file's SHA-256. These are short single-run
engineering measurements, not physical-hardware benchmarks.

| Measurement | 2.1 Home code | 2.2 candidate |
| --- | ---: | ---: |
| Initial window construction | 641 ms | 634 ms |
| Open Appearance | 2,230 ms | 9.5 ms |
| Process proportional memory | 624.6 MiB | 194.9 MiB |
| Largest sampled UI heartbeat gap | 2,236 ms | 125 ms |
| CPU during the short sample | 25.34% of one core | 24.98% of one core |

Evidence: `native-home-visible-baseline.json` and
`native-home-visible-candidate.json`. The improvement comes from bounded,
asynchronous wallpaper previews instead of decoding full-size artwork on the
UI thread. No meaningful initial-launch or idle-CPU improvement is claimed.
Real page navigation, preview replacement/missing-file handling, compact layout
and preference persistence were also tested. Earlier locked-session measurements
are retained but superseded by these visible-session samples.

Desktop-wide comparisons still need matched fresh boots and feature parity.
The later native idle sample included services retained after a GNOME fallback
test, so it is not a controlled desktop performance comparison.

Later clean-session samples use the same installed packages, VM hardware and
kernel, with a reboot between desktop types and no application windows open:

| Three 10-second samples | Native development session | GNOME fallback |
| --- | ---: | ---: |
| Account proportional memory | 405–411 MiB | 947–948 MiB |
| Whole guest used memory, excluding available | 738–739 MiB | 1,255–1,258 MiB |
| Account CPU, percent of one core | 0–0.1% | 0.7–3.19% |

Evidence: `idle-clean-native.json`, `idle-clean-gnome.json`. These are **development
baselines, not an equivalent-feature performance improvement**: GNOME has the
working widgets, full Productivity Bar and its normal login services. Native has
not ported those or full XDG autostart. Post-login settling time also differed,
and GNOME's first sample included more startup work. CPU excludes processes that
exit during a sample. Do not convert these values into a speedup or battery claim.

## Failures found and addressed

- A deeper failure-injection test found an upstream privacy defect in Debian's
  Wayfire 0.9.0-5: the protocol acknowledged a lock without hiding an existing
  Notes window when the locker submitted no surfaces. This blocks production
  acceptance of the unpatched module. Upstream PR #2550, later lock-surface
  ownership/output-lifetime fixes and a downstream opaque fallback are now built
  as a separately named `saffroncore-wayfire-security` module. Diagnostic readback
  initially masked a software-rendering completion problem: removing it left
  stale desktop regions. The final fallback uses an opaque full-output fill and
  `glFinish()` only on that failure path. Both acknowledged/no-surface locking
  and an immediate locker crash then passed pixel coverage (only 72 cursor pixels
  remained). Normal locking, wrong-password rejection, crash recovery and correct
  authentication also passed. Evidence: `native-no-surface-final.png`,
  `native-no-surface-early.png`, `native-lock-final-result.txt` and the corrected
  recovery screenshots. Exact presentation timing at the LOCKED event and
  physical/multi-display privacy remain acceptance gates; this is not a general
  security certification or a proven hardware-independent rendering root cause.
  Its exact Wayfire ABI dependency is temporary development policy, not a release
  solution for unattended compositor updates.
- The first crash-recovery harness started a daemonizing locker in a simple
  systemd unit, which killed its child. A desktop-window existence check alone
  did not prove the screen had unlocked. The corrected forking unit retained the
  locker, rejected a wrong password, accepted the correct one and restored a
  visibly usable Notes window (`native-recovery-authenticated-notes.png`). The
  earlier `native-lock-recovery-notes.png` is not successful-unlock evidence.
- The giant explosion shown in one Home screenshot was Wayfire's crashed-locker
  screen left by that faulty harness, not Home artwork or a Home crash. Repeated
  visible Home measurements after actual unlock use `native-home-visible-*`.
- Applications without desktop-entry files caused a Shelf callback TypeError.
  The entry lookup now handles that normal case and supplies an activatable
  generic running-window icon. Real developer/X11 windows are included in retests.
- Own Spaces initially passed the compositor's response wrapper into its view;
  unwrapping the output information fixed the real launch failure. Numeric text
  search now recognizes focus inside the search entry rather than switching spaces.
- Hotplug can briefly expose a zero-sized GDK monitor. Geometry events now
  coalesce before rebuilding surfaces, and wallpaper decoding waits for valid
  dimensions. The retest's shell journal has no Python callback exceptions.
- The first post-backport password retest entered a password before PAM's failed
  authentication delay completed. Waiting for rejection and retrying succeeded;
  PAM's delay was not changed.
- A later repeat of the original preservation snapshot differed only in
  `focus-until`, after the QA Focus timer expired. Personal files, Notes and
  account/password hashes still matched. The immediate before/after package
  upgrade check had already passed; that older snapshot is not reused to judge
  intentional later UI activity.

- Debian's Gtk4LayerShell GIR package did not pull in its shared library. The
  first native login failed. Added an explicit `libgtk4-layer-shell0` dependency;
  subsequent real logins succeeded.
- The library's search field consumed Escape. A capture-phase key controller
  now dismisses the overlay; launching Home/Notes/Ask also closes it first.
- A VM without audio hardware exposes PipeWire's Dummy Output. Its setters
  return success without changing volume. The native backend now distinguishes
  that null sink from a usable device; UI changes were retested with virtual HDA.
- Qt 6 Wayland launch initially failed while the QA dependency installation was
  still running. After `qt6-wayland` finished installing, the same forced-Wayland
  application opened. This was a test setup failure, not a shell fix.
- The first portal-cancel QA script tried to close an already-destroyed session.
  The portal had correctly denied sharing. The test now handles that lifecycle;
  denial and an actual shared frame were retested.

## Open gates and limitations

### Current acceptance status after alpha21

The native session runs without GNOME Shell, but removing GNOME packages still
removes Home, the native session and GDM in the actual APT simulation. Keep the
fallback. Remaining gates include full native Home/settings and accessibility
coverage, coherent Qt appearance, package ownership separation, permanent
greeter-failure behavior and maintenance of the pinned helper, physical graphics,
battery, touchpad, multi-monitor and suspend/resume testing, and final signed
OTA/recovery, ISO boot and fresh installation. No performance claim follows from
deleting inactive packages. Native PIN, on-screen keyboard and screen-reader
authentication integration are not complete. Individual dated results below
must not be mistaken for current omissions or universal certification.

The following December 6 sections are historical. Later dated checkpoints above
supersede only their corresponding findings, without rewriting frozen evidence.

### December 6 rendering and wallpaper checkpoint

Development resumed locally; published 2.1 and both feeds remain unchanged.
The following results are new and supersede only the matching Friday findings:

- The installed desktop wallpaper path now decodes off the GTK thread using one
  worker, a bounded latest-request queue and a 32 MiB/eight-image cache. Actual
  SVG decoding, replacement/cancellation, queue/cache limits, invalid input and
  shutdown passed in the disposable VM (`native-wallpaper-tests.txt`).
- The visible wallpaper-path benchmark measured dispatch 142.02 -> 3.05 ms,
  largest UI gap 149.66 -> 23.65 ms and ready time 142.00 -> 148.26 ms. Process PSS
  was 143.10 -> 143.72 MiB. These single-run VM measurements isolate this path;
  they are not overall desktop frame-time, battery or hardware speed claims.
  Evidence: `native-wallpaper-baseline.txt`, `native-wallpaper-final.txt`.
- Wallpaper switching reproduced stale partial frames on llvmpipe. Alternating
  synchronization off/on/off/on reproduced the failure and then complete frames.
  A separately named module now synchronizes existing frames only on llvmpipe or
  softpipe. Hardware/unknown renderers install no effect hook. It does not force
  redraws and can be disabled through its `enabled` option. This is a bounded
  compatibility workaround, not proof of the renderer's underlying defect.
- Final installed-package screenshots show complete Paper, Night and Orbit;
  a missing selection retains Orbit. The earlier `native-wallpaper-paths.txt`
  PASS wording was premature: its screenshots showed the defect. Use
  `native-wallpaper-final-*` and `native-render-checkpoint-20261206.txt` instead.
  The disposable `qa-sync` module was removed before this checkpoint.
- With the new rendering module loaded, the real PAM/crashed-locker recovery
  paths passed again. Both no-surface and immediate-crash pixel checks again
  left only 72 cursor pixels. Secure Boot remained enabled with integrity
  lockdown. This does not close the physical/multi-output or exact lock-event
  timing gates below.

The software workaround adds synchronization cost to rendered frames; measure
that cost under sustained software workloads before release. Physical Intel/AMD
rendering has not been exercised. The old Friday artifact checksum manifest is
historical and is not the manifest for these newly rebuilt development packages.

### December 6 native Productivity Bar checkpoint

The native adapter now implements the existing activity API, MPRIS controls,
optional artwork and Focus. These are newly exercised paths, not Friday results:

- Real session-bus validation, rate limits, owner-scoped IDs and per-connection
  limits passed (`native-productivity-api.txt`). Clicking both activity actions
  delivered them to the publisher; stopping that connection removed its activity
  (`native-productivity-provider-actions.txt`, `native-productivity-disconnected.png`).
- Visible pause/next/previous controls passed with both the controlled MPRIS
  fixture and real mpv plus Debian `mpv-mpris` (`native-real-media.json`). Optional
  local artwork changed with the track and disappeared when disabled; no remote
  provider or physical audio quality claim is implied by those screenshots.
- The read-only compositor bridge reported normal locking and a crashed locker
  as inhibited; publishing was rejected in both cases. A replacement PAM locker
  restored unlocked state after authentication (`native-productivity-lock.txt`).
  Removing the bridge also denied publishing; restoring it recovered correctly
  (`native-missing-bridge.txt`). The bridge cannot perform unlock operations.
- Home's actual Start/End Focus buttons changed the native timer and quiet mode,
  and its Ask button opened the existing Ask window (`native-home-actions.txt`,
  `native-home-focus-active.png`, `native-home-opens-ask.png`). Focus expiry, prior
  quiet settings, explicit user override and unrelated mako modes passed
  (`native-focus.txt`). No automatic package installation or restart was added.
- The final edge screenshots show reveal at the top edge over Home and retreat
  afterward. Left/center/right, opacity and disable preferences were captured.
  Earlier screenshots failed: an empty GTK box did not provide the required
  input target. The final three-pixel target is a styled button with no extra
  padding. Keyboard access remains Super+B and Escape. No private QA diagnostic
  logging is in the source or rebuilt package.
- Display add/remove during locking, followed by password unlock and App Library
  use, passed again after the bar port. This is a lifecycle test, not proof of
  content privacy on the unseen headless display or physical hotplug reliability.
- Repeated scope termination once left GDM's PAM worker waiting for the virtual
  terminal after the native processes had exited. The VM recovered when returned
  to its greeter VT. Native Log Out now exits its own shell and lets the supervisor
  close the compositor, without killing GDM's worker. The actual Cancel, confirm,
  return-to-GDM and fresh password-login path passed (`native-logout-visible.txt`).
  This is a desktop session fix, not a firmware or bootloader change.

### December 6 native notification menu checkpoint

The bar now has an on-demand notification menu backed by mako's existing store.
New VM checks, performed against the installed native package:

- Actual Open and Mark done buttons delivered actions to their originating
  test application. Dismiss moved the message to history; scrolling reached the
  older messages and the read-only history section (`native-notifications-actions.json`,
  `native-notifications-menu.png`, `native-notifications-history-bottom.png`).
- Temporarily stopping the notification daemon produced a bounded timeout and
  a usable Refresh action after it resumed. The first retry required moving the
  pointer away; the final UI keeps the input target enabled and coalesces clicks
  with a busy guard. VM click injection also now nudges the tablet position after
  login, because repeating its cached absolute coordinates could miss a surface.
  Use the final recovered screenshot, not the earlier failed retry captures.
- Removing only the read-only compositor bridge closed the menu on Refresh.
  Restoring it recovered; PAM lock/unlock hid the desktop and returned to the
  session. Escape restored normal banners without changing the user's setting.
  Evidence: `native-notifications-resilience.txt` and its screenshots. Existing
  Focus expiry/override/prior-quiet tests also passed after temporary banner
  suppression was added.
- A real 2.2 MB message remained dismissible in a compact oversized-message card,
  alongside other history. Its body was not materialized in Python. Real GLib
  decoding tests capped rows at 50 per list, retained ordinary actions and used
  less than 1 MiB of traced Python allocations (`native-notifications-decoding.txt`,
  `native-notifications-large-visible.png`, `native-notifications-large-dismissed.txt`).
  Entries above 32 KiB are represented without their body/actions; this does not
  bound the notification daemon's own memory or the D-Bus transport buffer.

There is no idle history polling or second store. New arrivals require Refresh
or reopening; closed-message signals refresh an open menu. Live counts and
bar-origin banner animations are not implemented in this native adapter yet.
Historical entries are read-only because mako only invokes active-message actions.
The separate GNOME notification implementation remains unchanged.

At the December 6 checkpoint, this was not yet feature parity. The transitional notification daemon is mako.
Widgets, full Shelf editing,
native Spaces polish, Home's native settings adapters, branded lock-screen UI,
PIN authentication and a consistent Qt/GTK appearance still need work.

At that historical checkpoint, Home's GNOME device-panel links were not native
settings, and the test account had no Flathub remote. Alpha10 subsequently tested
repository setup and real GTK sandbox integration; later stages added native
Home panels and the branded locker. Use those dated results above. Keep the
fallback for settings not yet ported. No store was added by the native package;
the fallback baseline still has GNOME Software installed.

Visible black/damaged regions occur during some Wayfire animations in the
software-rendered VM. Physical GPU testing and a compositor/rendering investigation
are required. No buttery-smooth or frame-time claim is made. Multi-monitor,
suspend/resume, battery drain, accessibility/screen-reader coverage and touchpad
latency on physical hardware are untested.
The renderer journal identifies Mesa `25.0.7-2+deb13u1`, GLES 3.2 and llvmpipe
`LLVM 19.1.7, 256 bits`, after EGL falls back to `kms_swrast`. XWayland disables
glamor on this software renderer. These are observed environment details, not a
proven explanation for the damaged regions (`native-renderer-journal.txt`).

The first native memory sample accidentally included an open library and initial
rendering work. It is retained as `native-idle-initial.json` but is not a valid
performance win. The original GNOME baseline is `gnome-idle.json`; matched clean
measurements must include the same services and explain missing feature parity.

No frozen signed payload, actual OTA/recovery workflow, new ISO boot or
fresh installation has been tested for 2.2. The public release-acceptance gates
are not met. Do not publish or switch the default desktop based on this record.
