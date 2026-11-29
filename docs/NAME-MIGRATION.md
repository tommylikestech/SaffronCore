# SaffronCore name migration

The current product, repository, packages, applications, service names, desktop extension, settings schema, artwork labels and signed update feed are named **SaffronCore**. The release is **Version 1 First Release**, internal desktop `1.2.10` and updater `1.2.10-1`.

For a previously installed Saffron preview, install the complete SaffronCore USB/local package and finish its restart update once. This works from the existing desktop without booting another ISO. The old client cannot consume the renamed package/feed identities. After migration, the configured HTTPS text feed provides future updates.

The migration replaces the old desktop/updater packages, removes their obsolete launchers and conffiles, moves per-user Notes/Tasks and welcome state when the destination does not already exist, maps favorites and extension settings, and retains custom wallpaper and unrelated extensions. If both old and new data directories already exist, it keeps both rather than overwrite data. Modified vendor configuration files are backed up under `/var/backups/saffroncore/rename/` before their renamed equivalents are restored. Usernames and passwords are unchanged.

Existing EFI directories, firmware labels, BootOrder, fallback files and the GRUB menu are deliberately preserved. They may still contain the former name because renaming an active boot path can strand an installation. Fresh installations use `EFI/SaffronCore/`; upgraded installations continue using their already-working loader. This is compatibility data, not current product branding. The updated Plymouth splash is included in regenerated initramfs files without rewriting EFI entries.

Old names occur only in explicit migration code, tests, historical release artifacts and the immutable signed archive under `updates/legacy/`. Those signed bytes must not be cosmetically rewritten: doing so would invalidate their signatures or checksums. New releases use the new name throughout. The repository remains private. This change does not establish trademark clearance for the new name.
