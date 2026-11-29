# SaffronCore editions and updates · design only

This file records the requested future direction. No updater, remote URL, timer, publishing workflow, or GitHub integration is enabled in version 1.

## Editions

The first release is `generic` for x86-64 Intel and AMD. Future `intel` and `amd` editions should be thin profiles of the same Debian base, sharing the installer, desktop, recovery behavior and security fixes.

| Edition | Potential additions | Compatibility rule |
| --- | --- | --- |
| generic | Both microcodes, supported Mesa drivers, automatic CPU scaling | Baseline for every supported x86-64 PC |
| intel | Validated Intel graphics/media stack, generation-specific power/thermal defaults | Check CPUID and devices before enabling any specific settings |
| amd | Validated AMD P-state, Radeon graphics and platform power defaults | Check CPU generation, ACPI support and graphics hardware |

Keep the generic kernel available as a fallback. CPU manufacturer alone is not enough to pick aggressive tuning: an Intel desktop, hybrid-core laptop, and older Core laptop can need different settings. Use a hardware matrix including CPU family/model, iGPU/dGPU, firmware and kernel. Measure latency, throughput, battery use, temperatures and regressions against generic before claiming faster performance. Do not compile the entire distribution with `-march=native` on the build machine.

An edition package may add defaults, but never silently change repositories across Debian releases or overwrite the user's appearance/power choices. Unsupported hardware falls back to generic behavior. A user can opt into another edition after seeing its compatibility status.

## A static manifest, without the GitHub releases API

Host a small `stable.json` and a detached Ed25519 signature on static HTTPS hosting. GitHub Pages could eventually serve the files, but no GitHub API request is needed. Downloads can live on any HTTPS file server. A conceptual document:

```json
{
  "schema": 1,
  "sequence": 12,
  "generated_at": "2027-02-01T12:00:00Z",
  "expires_at": "2027-03-01T12:00:00Z",
  "channel": "stable",
  "releases": [
    {
      "version": "1.1.0",
      "edition": "generic",
      "architecture": "amd64",
      "debian_base": "trixie",
      "minimum_updater": "1.0.0",
      "delivery": "apt-repository",
      "repository": "https://updates.example.invalid/saffroncore",
      "suite": "solstice",
      "notes": "https://updates.example.invalid/notes/1.1.0",
      "reboot_required": false
    }
  ]
}
```

All addresses above are intentionally nonfunctional examples. Do not ship an active checker until hosting, signing keys and recovery have been set up.

The client verifies the signature against an embedded release key **before trusting any fields**. HTTPS and SHA-256 alone do not authenticate an update publisher. Persist the highest sequence accepted, reject rollbacks/expired metadata, support signed key rotation, enforce size limits and a strict schema, compare versions correctly, and treat notes as inert text. Never run commands supplied by a manifest. Do not expose a generic root shell through the updater.

## Delivery

Use the signed manifest for discovery and the edition decision. Use a signed APT repository for installation, dependencies and package transaction recovery. A full ISO is for new installations/recovery, not something to write over a running laptop. Each downloaded package is verified by APT; optional offline bundles also need signed metadata, byte length and SHA-256.

SaffronCore-specific changes should ship as normal Debian packages such as `saffroncore-desktop`, `saffroncore-edition-intel` and `saffroncore-edition-amd`. Preserve Debian security sources. Cross-base migrations need a separate, tested upgrade flow. Interrupted downloads are resumable; interrupted package transactions offer a clear repair route. Keep a previously working kernel in GRUB.

## Deliberately noticeable reminders

The desired experience is closer to a phone update: a persistent update card, a notification when a new release arrives, another reminder the next day, download progress, and a visible “Restart to finish” state. Include **Later**, **Tonight**, and **Restart now**, and honor quiet hours, presentations, low battery and metered connections. Never unexpectedly reboot or discard work. Downloads may be automatic only after the user enables that setting; installation needing root uses a narrowly scoped authenticated helper.

Before release, test wrong signatures, rollback attempts, stale caches, expired metadata, no internet, clock skew, low disk space, power loss, mismatched editions and an interrupted APT transaction. These are requirements for the future updater, not implemented features of version 1.
