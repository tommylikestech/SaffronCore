# SaffronCore security

Home → Security reports the state of the current machine. SaffronCore 2.0.0 retains Debian 13's maintained kernel, signed package repositories, AppArmor support, Wayland desktop and firmware security mitigations. These measures reduce specific risks; they do not make every application trustworthy or guarantee that a computer cannot be compromised.

## Updates

Signed Debian package metadata is refreshed daily through APT's existing timer. Open System Update → Package updates to review and install available fixes. Refreshing metadata does not install packages or restart the computer. SaffronCore releases are checked separately against the signed HTTPS text catalog. Stable is the default for new installations; an explicitly saved Testing preference is preserved.

The OTA client checks catalog signatures, expiry, channel, monotonic sequences, package identity, size and SHA-256. Privileged helpers repeat the checks. An existing newer package is not silently downgraded. USB/local update bundles remain available when a network update cannot be completed. Back up important files; these updates are not an atomic disk snapshot.

## Firewall

On the first normal boot after installing 1.4.0, SaffronCore checks for existing firewall configuration and listening network services. If neither needs preservation, it enables its incoming-connection firewall. An existing firewall or server setup is left in place and reported in Home → Security. This check does not run in a live session, and it is not repeated to override a later administrator decision.

The default permits outgoing connections, replies to established connections, loopback, ICMP/IPv6 neighbor discovery, DHCP and mDNS discovery. Other unsolicited incoming connections are dropped. It does not claim to sandbox apps or protect a user from a malicious site or downloaded program.

The rules are in `/etc/saffroncore/firewall.nft`, in their own `inet saffroncore` table. They never flush another firewall's rules. Administrators who intentionally run a network server can add the necessary rule inside the input chain, for example `tcp dport 22 accept` for SSH. Restrict the source network where appropriate. Check and apply edited rules with:

```sh
sudo nft --check --file /etc/saffroncore/firewall.nft
sudo systemctl reload saffroncore-firewall.service
```

To explicitly enable the SaffronCore firewall after reviewing an existing service setup, use `sudo systemctl enable --now saffroncore-firewall.service`. Add any required remote-administration allowance first. To disable it, use `sudo systemctl disable --now saffroncore-firewall.service`. This removes only SaffronCore's table. An administrator's other firewall may still filter traffic.

## Kernel and account safeguards

The packaged sysctl defaults restrict kernel-log/address disclosure, unprivileged BPF, unrelated-process tracing, and unsafe shared-directory links/files. ICMP redirects are not accepted. Browser/container user namespaces and kernel security mitigations are retained. Administrators can supply later sysctl overrides for a documented need; Home reports when important defaults differ. New settings take effect at the next normal boot.

Installed user accounts retain their selected passwords. The live account and installer are removed from a completed installation. Root login remains locked; privileged package/system operations require administrator authentication. Account recovery is an explicit administrator operation and does not delete home files or silently reset passwords.

AppArmor's kernel being enabled does not mean every app has an enforcing profile. Secure Boot is reported separately and depends on the firmware and selected boot mode. Disk encryption is also separate: Home reports whether a crypt device appears in the root filesystem's backing-device chain. It does not assess every data disk or promise protection for unencrypted files.

## Local .deb packages

Opening a .deb starts the small SaffronCore Package Installer. Inspection is unprivileged and does not execute package scripts. The installer shows package identity and the dependency plan before requesting administrator authentication. The privileged helper opens the file using the requesting user's credentials, copies and verifies the selected bytes, and checks the plan again. It refuses unexpected file types, changed files/plans, unsupported architectures and plans that remove software. Existing package-manager locks and pending offline updates are respected.

A local .deb is not automatically authenticated by a publisher signature. Install one only when you trust its source: installation can execute its maintainer scripts as root. Dependencies use the configured APT repositories and their normal authentication. There is no automatic reboot. Logs are stored privately in `/var/log/saffroncore-package-install.log`. A failed install can leave packages needing repair; review its error and log before retrying.

## Firmware and installation

The operating system includes no Acer BIOS image and does not flash firmware. Its UEFI installer preserves existing boot variables and EFI fallback files. Disk partitioning can still destroy data if the wrong erase/replace option is selected. Review the partition summary and maintain a recovery route, especially for dual boot. See [BOOT-POLICY.md](BOOT-POLICY.md).

See the release verification report for the configurations actually tested. Physical devices, additional extensions, third-party repositories and arbitrary packages expand the security and compatibility surface.
