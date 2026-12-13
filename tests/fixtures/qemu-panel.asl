// SaffronCore, GPL-3.0-or-later, 2026. Disposable QEMU test only.
// Do not ship this SSDT or load it on real hardware. The VM's Virtio VGA
// is PCI 00:01.0. Store changes only in interpreter memory. No hardware I/O.
DefinitionBlock ("", "SSDT", 2, "SAFFQA", "PANELQA", 1)
{
    External (\_SB.PCI0.S08, DeviceObj)
    Scope (\_SB.PCI0.S08)
    {
        Method (_DOD, 0, NotSerialized)
        {
            Return (Package () { 0x80010400 })
        }
        Method (_DOS, 1, NotSerialized) { }
        Device (QLCD)
        {
            Name (_ADR, 0x0400)
            Name (BRIT, 50)
            Method (_BCL, 0, NotSerialized)
            {
                Return (Package () { 80, 50, 0, 5, 10, 15, 20, 25, 30, 35, 40,
                                     45, 50, 55, 60, 65, 70, 75, 80, 85, 90, 95, 100 })
            }
            Method (_BCM, 1, Serialized) { Store (Arg0, BRIT) }
            Method (_BQC, 0, Serialized) { Return (BRIT) }
        }
    }
}
