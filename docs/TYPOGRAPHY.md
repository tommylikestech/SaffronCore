# Typography

SaffronCore 1.4.0 uses Inter 11 for the desktop interface and reading, with
semibold window titles and the system monospace family for code. Inter is a
third-party typeface by the Inter Project Authors, not a SaffronCore original.
The Debian `fonts-inter` package carries its copyright and license notices in
`/usr/share/doc/fonts-inter/copyright`; the fonts retain their upstream license.
See the [Inter project](https://github.com/rsms/inter).

Home uses a relative type scale and restrained medium/semibold headings. The
shell inherits the user's interface font rather than forcing a font family in
each custom surface. Existing user-selected fonts and accessibility scaling
are retained during updates. Font settings are not locked.

Open **SaffronCore Home → Appearance → Typography** to select interface,
reading, or monospace fonts, or restore the SaffronCore defaults. Applications
with their own typography controls can retain those choices. GNOME
Accessibility continues to provide text scaling and high-contrast settings.

The font is installed locally; displaying text does not fetch web fonts or
contact a font service. No proprietary Apple or Huawei fonts are included.
