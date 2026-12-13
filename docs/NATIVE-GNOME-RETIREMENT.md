# Retiring GNOME from the native edition

> Historical alpha record. See the [2.2 Beta 1 update and verification](VERIFICATION-2.2.0-beta1.md) for the current migration, source coverage and release limits.

The user authorized this change after the native desktop works. On December 12,
alpha23 completed an actual GNOME removal, reboot and password login in the
disposable VM. Published 2.1 and both update feeds remain unchanged. Production
publication is a separate gate. The older audit below explains the dependency
failure that this package split corrects; it is not the current resolver result.

## Implemented transition (alpha23)

The core owns shared preferences/artwork; the shell package owns shared Ask and
search; Home has no GNOME Control Center dependency. The optional
`saffroncore-gnome-session` owns the extension and GNOME/GDM dependencies/defaults.
Versioned Breaks/Replaces and real APT upgrades transferred ownership successfully.
The native profile adds the SDDM greeter and native packages without selecting a
display manager in package scripts. GTK, keyring, shared schemas and the existing
NetworkManager secret agent remain useful services, not a running GNOME desktop.

After explicitly selecting SDDM in the VM, APT removed the GNOME adapter, Shell,
Control Center, session, settings daemon, GDM and Software. Twelve SaffronCore
packages remained installed with clean dpkg state. A normal reboot and password
login passed, as did existing files, Notes, passwords, network profiles and EFI
preservation checks. Native Home account-management actions also passed through
real AccountsService and polkit. The saved pin for the removed store exposed a
Home page crash; alpha24 handles missing desktop entries without deleting pins.

Native recovery bundles carry all profiles but select only the installed one;
an ordinary native update must not reinstall GNOME or silently retire it on an
older GNOME installation. See the verification record for signed update coverage.
The native image recipe is implemented; final ISO/fresh-install acceptance,
physical hardware and accessibility remain separate open gates.

## Historical dependency audit (before alpha23)

An APT simulation on the installed alpha10 VM attempted to remove `gnome-shell`,
`gnome-session`, `gnome-control-center` and `gnome-software`. It would also remove
`gdm3`, `saffroncore-desktop`, `saffroncore-home`, `saffroncore-shell` and
`saffroncore-native-session`. That would destroy the working login/session path.
The simulation is retained as `native-alpha11-gnome-removal-simulation.txt`.

Repeated against the installed alpha16 package set on December 9, the resolver
still removes Home, the native session, the desktop metapackage, the shared shell
package and GDM. Evidence: `native-alpha16-gnome-removal-simulation.txt`. The
independent sign-in prototype and isolated crash correction do not resolve these
package ownership/settings dependencies or complete migration acceptance.

The alpha21 installed-set simulation on December 9 confirms the same removals
(`native-alpha21-gnome-removal-simulation.txt`). Improved lock presentation and
Unicode password tests do not resolve this dependency graph. No removal was run.

The dependencies explain the result:

- `saffroncore-shell` still combines the GNOME extension with shared Ask and
  preference-schema files, and requires GNOME Shell 48.
- Home requires GNOME Control Center because several device settings still use
  it in the fallback session.
- The desktop metapackage explicitly assembles GNOME Shell, extensions and
  device settings.
- GDM supplies the existing tested password login and requires GNOME components.
- The native package still consumes those shared SaffronCore packages.

The native session itself does not run GNOME Shell. Disk dependency removal and
runtime performance are separate measurements; deleting an inactive package
does not establish a responsiveness improvement. Shared GTK, GSettings, portals,
keyring and hardware/security services must be accounted for by actual use.

## Replacement sequence

1. Complete everyday native Home settings, input, application compatibility,
   accessibility and lock/authentication acceptance. Preserve current preferences
   and administrative authorization. Do not remove libraries merely because a
   package has GNOME in its name.
2. Separate the GNOME-specific dependency boundary from the shared SaffronCore
   applications/schema files and the native metapackage. The fallback package
   should own the GNOME dependency. Verify installation, upgrade, removal and
   recovery against the real package resolver.
3. Evaluate an established PAM-aware Wayland login manager/greeter to replace
   GDM. Test normal/failed authentication, session selection, logout, boot,
   locking, suspend/resume, user switching and failure recovery. Preserve
   passwords, Secure Boot and boot priority. Do not substitute an untested
   authentication UI or remove GDM before a working replacement exists.
4. Make a native image package profile without GNOME Shell, extensions,
   redundant settings applications or a mandatory store. Keep user applications
   and native/Flatpak compatibility. Audit actual image packages and services.
5. In disposable machines, exercise the final removal/migration plan with
   existing files, preferences and accounts. Test an actual fresh install and
   signed in-place upgrade, including cancel/recovery paths. Only then retire
   the GNOME fallback from that release's default/native installation.

## Optimization evidence

### Concrete package boundaries to resolve next

`packages/components.json` and the final installed package inventory identify
the following ownership changes. This is a migration design, not a modified
dependency graph in alpha11.

| Current owner | Shared/native consumers | Required separation |
| --- | --- | --- |
| `saffroncore-shell` | Ask, Compass, search, media artwork and the shared preference schema | Separate shared files from `usr/share/gnome-shell/extensions/saffroncore@saffroncore.local`; only the GNOME adapter should require GNOME Shell 48. |
| `saffroncore-home` | The single GTK Home application and update pages | Move the GNOME Control Center dependency to the fallback profile only after native device/settings parity. Keep Home and its launcher identity. |
| `saffroncore-desktop` | Branding, OS identity, security defaults and installer integration, mixed with GNOME defaults | Split shared system integration from GNOME session/extensions/defaults before creating a native-only image profile. Preserve firewall/AppArmor and boot policy. |
| `gdm3` | Password login, session choice and readiness handshake | Replace with an evaluated PAM/logind-aware login path, then test the complete authentication/lifecycle contract before removing GDM. |

Retain preference schema IDs and paths during the package split so existing
customization survives. New file ownership needs versioned Breaks/Replaces and
real old-to-new APT upgrade/downgrade/removal tests; merely editing Depends can
leave file conflicts or uninstall essential components. The current recovery
bundle assumes six components. Its manifest, helper identity checks and signed
migration tests must change together if that set changes. Do not silently put
new native packages into an existing signed payload or rewrite frozen artifacts.

`network-manager-gnome` is currently used for the established NetworkManager
secret-agent path. Its name alone is not justification for removing it; replacing
it needs real Wi-Fi/VPN credential, cancellation, keyring and authorization tests.
GTK, libadwaita, shared schemas, portal implementations and ordinary GNOME apps
may remain useful without GNOME Shell running.

### Measurement requirements

Use the same hardware, workload, power mode, graphics path and feature set for
before/after comparisons. Record idle account PSS and background CPU, login and
application launch timings, Home interaction costs, frame timing, gestures,
multi-monitor behavior and battery/suspend results. Distinguish fresh-login
measurements from sessions that have activated file, network and Flatpak services.
Keep reduced motion and other explicit user choices. Optimize observed hot paths
and unnecessary service activation, then rerun the affected real workflows.

Alpha10's post-workflow VM observation was 653.66–653.68 MiB account PSS and
0–0.10% of one CPU core over 30 seconds. It is not a physical-laptop result, a
memory ceiling or a matched GNOME comparison. No optimization gain is claimed
from this audit. Hardware and final ISO/OTA acceptance remain open.
