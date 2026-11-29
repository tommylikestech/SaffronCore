import importlib.util
import pathlib
import unittest
from unittest.mock import patch

module_path = pathlib.Path(__file__).resolve().parents[1] / 'packages/saffroncore-desktop/root/usr/share/saffroncore/hardware.py'
spec = importlib.util.spec_from_file_location('hardware', module_path)
hardware = importlib.util.module_from_spec(spec)
spec.loader.exec_module(hardware)


class HardwareTests(unittest.TestCase):
    def facts(self, vendor):
        def fake_read(path, default='Unavailable'):
            return {'/proc/cpuinfo': f'vendor_id : {vendor}\nmodel name : Test CPU\nmicrocode : 0x123\n', '/proc/meminfo': 'MemTotal: 8388608 kB\n'}.get(path, default)
        with patch.object(hardware, 'read', side_effect=fake_read), patch.object(hardware, 'command', return_value='Unavailable'), patch.object(hardware.Path, 'glob', return_value=[]):
            return hardware.snapshot()

    def test_intel_and_amd_are_detected_without_forcing_drivers(self):
        for identifier, vendor in [('GenuineIntel', 'Intel'), ('AuthenticAMD', 'AMD')]:
            data = self.facts(identifier)
            self.assertEqual(data['vendor'], vendor)
            self.assertEqual(data['memory_gib'], 8)
            self.assertEqual(data['scaling_driver'], 'Unavailable')
            self.assertEqual(data['graphics_drivers'], [])

    def test_unrecognized_vendor_stays_honest(self):
        self.assertEqual(self.facts('VirtualCPU')['vendor'], 'VirtualCPU')

    def test_missing_command_does_not_crash_dashboard(self):
        self.assertEqual(hardware.command(['/no/such/saffroncore-command']), 'Unavailable')


if __name__ == '__main__':
    unittest.main()
