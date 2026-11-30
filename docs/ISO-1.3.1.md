# SaffronCore 1.3.1 installation image — Testing

The 1.3.1 image is undergoing boot/install validation. The emergency OTA and USB package patch is available now; the ISO will be attached to the same release after validation. This image includes the 1.3.1 desktop and updater, Debian 13, GNOME 48, and support packages for 64-bit Intel and AMD PCs. It is a live desktop with the Calamares installer.

## Use the image

1. Verify the ISO against `ISO-SHA256SUMS`. On Linux, run `sha256sum saffroncore-1.3.1-amd64.iso`; on Windows, run `Get-FileHash .\saffroncore-1.3.1-amd64.iso -Algorithm SHA256` in PowerShell. Compare the complete hash with the ISO's line in the checksum file.
2. Write the image to an 8 GB or larger USB using a disk-image writer. This erases that USB. Copying the `.iso` file to an ordinary USB does not make it bootable.
3. Boot the USB and test the live desktop. Live account: **saffroncore**, password **live**. Live-session changes are temporary.
4. Open **Install SaffronCore**. Review the selected disk and partition plan carefully. Erase-disk installation destroys the selected disk's contents; do not select it if you intend to keep another operating system or data there.
5. Choose your own account and password. Once installation completes, shut down, remove the USB, and start the installed system.

Existing users can keep their installation and use the [OTA or USB package update](VERSION-1.3.1.md) instead. The package-update USB does not need to boot. The ISO is not an in-place upgrade tool.

## Boot behavior

The image retains the hybrid legacy BIOS / UEFI layout and Debian's signed shim/GRUB chain. SaffronCore does not contain or flash Acer firmware. Its UEFI installer uses `--no-nvram`, preserves existing EFI fallback files and does not rearrange BootOrder. With another operating system present, you may need an existing boot manager or firmware file picker to select `EFI/SaffronCore/shimx64.efi`. See the [boot policy](BOOT-POLICY.md).

This is experimental software. Physical Acer Aspire 14 AI hardware has not been tested here. Back up first, use at your own risk, and read the [risk notice](../RISK-NOTICE.txt). A virtual-machine test cannot guarantee laptop firmware, Wi-Fi, suspend, fingerprint or dual-boot behavior.

## Build inputs

This is a package-only refresh of the published Version 1 ISO. The Debian package list, kernel and signed boot binaries are unchanged; only the two SaffronCore packages advance to 1.3.1. The [existing Debian corresponding-source archives](CORRESPONDING-SOURCE.md) cover those unchanged upstream packages. SaffronCore package source remains at tag `v1.3.1`.

| Input | SHA-256 |
| --- | --- |
| Original `saffroncore-version-1-first-release-amd64.iso` | `77a72ef7d8afd3c6feeb03e610dfe2b67311bbd6e428ccf009883197c09e0005` |
| `saffroncore-desktop_1.3.1_all.deb` | `67a9998cfee4781e806acf40fda79041d1f86877d44edce171e60a4603a1a791` |
| `saffroncore-recovery-update_1.3.1_all.deb` | `cef40edc9e0258a0d387478d5bddeaaf436d87c00c5edae7faf6da3128207c72` |

On a Linux build host with the dependencies listed in the repository README:

```sh
sudo python3 scripts/refresh-live-image.py \
  saffroncore-version-1-first-release-amd64.iso \
  saffroncore-desktop_1.3.1_all.deb \
  saffroncore-recovery-update_1.3.1_all.deb \
  saffroncore-1.3.1-amd64.iso \
  --workdir /var/tmp/saffroncore-1.3.1-image
```

Use an empty work directory on a Linux filesystem. The script retains it for inspection. This is a repeatable maintenance recipe, not a claim of byte-identical reproducibility.
