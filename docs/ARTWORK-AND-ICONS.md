# Artwork and icons

SaffronCore retains its original rounded, colored icon set, including the Files, browser, Calendar, Settings, store, Notes, Terminal, music, photo, video, calculator, monitor, mail, office and weather tiles. It also supplies the project logo, app-library, Ask, updater and Focus icons. The colored icons are drawn by SVG paths and geometric shapes in `scripts/signature-assets.py`; the Focus symbol is a separate SVG. Wallpaper sources are SVG files in the package, with procedural generators in `scripts/signature-assets.py`, `scripts/remake-assets.py` and `scripts/generate-assets.py`. The installer and boot PNGs are rendered from these sources by `scripts/generate-assets.py`. No reference photos of HarmonyOS are packaged as desktop artwork.

The 36 generic application-icon overrides from 1.3.1 are retained unchanged. For example, the Firefox entry uses a globe drawing from the project generator, not a copy of the Firefox logo. Application IDs map drawings to launchers; they do not claim endorsement or ownership of those applications. The theme inherits **Papirus, Adwaita and hicolor** for icons it does not supply. Inherited icons are not claimed as SaffronCore artwork. Debian's `adwaita-icon-theme`, `papirus-icon-theme`, installed application packages and font packages retain their own notices under `/usr/share/doc/<package>/copyright`. Inter and other installed fonts are not relicensed as SaffronCore artwork.

Version 2.0.0 adds two original vector icons for the integrated update pages:
SaffronCore releases use the project mark with renewal arrows; package updates
use stacked packages with an upload arrow. Their editable paths are in
`scripts/signature-assets.py`. Both are included in the updater so the fallback
window on older desktops has the same artwork. Existing app icons are retained.

Version 2.0.1 adds original rounded sound, Wi-Fi and battery state symbols in
`scripts/status-assets.py`. The SaffronCore cursor's editable vector paths and
animation frames are in `scripts/cursor-assets.py`; `rsvg-convert` and
`xcursorgen` build its four sizes. Unprovided cursor names inherit Adwaita.
The Fastfetch text mark is an original terminal rendering of the project motif
in `usr/share/saffroncore/fastfetch-logo.txt`. Existing app artwork is retained.

Project SVG/PNG artwork is distributed under the repository's GPL-3.0-or-later license. See [logo provenance](LOGO-PROVENANCE.md), [third-party sources](THIRD-PARTY.md) and [corresponding-source records](CORRESPONDING-SOURCE.md). Screenshots are captures of disposable QA desktops; they are distinct from assets installed in the operating system. The removed 1.3.0 download inventory is a historical record, not a source of artwork for this build.

The review checks provenance, package notices and the files actually shipped. It does not establish worldwide trademark uniqueness or guarantee that no third party could assert rights in a design.

## Review evidence

Keep existing artwork during review. Remove or replace an asset only when a
specific, documented rights or licensing problem is identified. Third-party
ownership alone is not such a problem when the applicable license permits
distribution and its conditions are met. Record the source, license and
specific issue before changing an asset; speculative resemblance alone is
not a removal criterion. Absence of a discovered issue is not legal clearance.

The restored SVG files and generator were compared with the existing 1.3.1
repository revision. The generator embeds vector paths, circles, rectangles
and text; it does not fetch or embed proprietary icon image files. The
packaged SVGs contain no external image references. This is a source and
license review, not proof that independently drawn shapes cannot resemble
another design. Papirus is included from Debian with its GPL license and
notices, not copied from an unlicensed image collection.
