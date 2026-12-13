# SaffronCore 2.1.0 Stable

2.1.0 is the main release. The signed 2.1.0 packages and ISO are identical to
the previously tested build. The installer and About may still say Testing.
Users who opted into Testing should select **Stable** for future stable updates.
No reinstall or second 2.1 update is needed.

The Productivity Bar rests as a compact orb and expands on hover or Super+B.
Opacity and media artwork are configurable. Lock-screen controls include Glass
and Minimal styles, clock size, date and greeting. Native authentication and the
user's reduced-motion and desktop preferences are retained.

Home > Notifications & lock > Accounts & sign-in requires matching passwords of
4–256 characters for password changes and new standard accounts. New accounts
still require administrator approval. The private alpha's password-free creation
option is removed. Longer unique passphrases provide better protection.

Existing accounts and credentials are preserved during an update. If you used
the password-free option in Internal Alpha 1, choose your own password through
Home. The updater does not invent passwords or silently lock accounts out.
Login keyrings retain their saved secrets and may ask for their old password.

## Update an existing installation

Back up your files, then open Home > SaffronCore updates. Under Channel & update
source, select **Stable**, leave the token empty, and choose **Check for updates**.
Choose **Download & prepare** only when the newer release is offered. Save your
work, then explicitly choose **Restart & install**. Preparing can be cancelled.
The updater reads a signed ordinary HTTPS text file; it does not use GitHub's API.

USB/local updates are the recommended fallback if OTA fails. Use the complete
2.1.0 USB bundle and its included START-HERE.txt. No USB boot or BIOS change is
needed for this update. The installer ISO is for a fresh installation.

Home > Apps & system handles Debian package updates separately. Checking does
not install packages, and login checks only notify; they never install or restart.

Switching back to Stable changes future update checks. It does not downgrade an
installed 2.1. Restore a full backup or VM snapshot to return to 2.0.1.

See the [verification record](VERIFICATION-2.1.0.md), [boot policy](BOOT-POLICY.md)
and [risk notice](../RISK-NOTICE.txt). Testing is not a guarantee of compatibility
with every physical laptop, encrypted installation or dual-boot arrangement.
