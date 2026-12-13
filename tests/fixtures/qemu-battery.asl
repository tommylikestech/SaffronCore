// SaffronCore Project, GPL-3.0-or-later, 2026.
// DISPOSABLE QEMU FIXTURE ONLY. Never install this table on real hardware or
// include it in an operating-system image. It describes a fixed 55% battery,
// not a physical battery's changing capacity, charging or safety limits.
// Interface: ACPI 6.6, section 10.2.2. Compile with iasl outside image staging.
DefinitionBlock ("", "SSDT", 2, "SAFFQA", "BATTEST", 1)
{
    Scope (\_SB)
    {
        Device (QBAT)
        {
            Name (_HID, EisaId ("PNP0C0A"))
            Name (_UID, Zero)
            Method (_STA, 0, NotSerialized) { Return (0x1F) }
            Method (_BIF, 0, NotSerialized)
            {
                Return (Package (13) {
                    0, 50000, 50000, 1, 11000, 5000, 1000, 1, 1,
                    "QEMU QA Battery", "QA-ONLY", "LION", "SaffronCore QA"
                })
            }
            Method (_BIX, 0, NotSerialized)
            {
                Return (Package (21) {
                    1, 0, 50000, 50000, 1, 11000, 5000, 1000,
                    100, 95000, 1000, 100, 1000, 100, 1, 1,
                    "QEMU QA Battery", "QA-ONLY", "LION", "SaffronCore QA", 0
                })
            }
            Method (_BST, 0, NotSerialized) { Return (Package (4) {1, 5000, 27500, 11000}) }
        }
        Device (QAC0)
        {
            Name (_HID, "ACPI0003")
            Name (_UID, Zero)
            Method (_STA, 0, NotSerialized) { Return (0x0F) }
            Method (_PSR, 0, NotSerialized) { Return (Zero) }
        }
    }
}
