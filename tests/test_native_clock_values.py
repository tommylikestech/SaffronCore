"""Clock-setting boundaries: nonexistent and repeated local times must be explicit."""
import sys,unittest
from pathlib import Path
from datetime import timezone
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'packages/saffroncore-native-session/root/usr/share/saffroncore/native'))
from clock_values import wall_candidates,microseconds

class ClockValues(unittest.TestCase):
    def test_spring_gap_is_not_normalized(self):
        self.assertEqual(wall_candidates('America/New_York',2026,3,8,2,30),[])

    def test_fall_repeat_has_two_distinct_instants(self):
        values=wall_candidates('America/New_York',2026,11,1,1,30)
        self.assertEqual([v.astimezone(timezone.utc).isoformat() for v in values],
            ['2026-11-01T05:30:00+00:00','2026-11-01T06:30:00+00:00'])
        self.assertEqual(microseconds(values[1])-microseconds(values[0]),3600000000)

    def test_utc_is_not_falsely_ambiguous(self):
        values=wall_candidates('UTC',1970,1,1,0,0)
        self.assertEqual(len(values),1);self.assertEqual(microseconds(values[0]),0)

    def test_half_hour_transition(self):
        self.assertEqual(wall_candidates('Australia/Lord_Howe',2026,10,4,2,15),[])
        values=wall_candidates('Australia/Lord_Howe',2026,4,5,1,45)
        self.assertEqual(len(values),2)
        self.assertEqual(microseconds(values[1])-microseconds(values[0]),1800000000)

    def test_leap_date_and_bounds(self):
        self.assertEqual(len(wall_candidates('UTC',2028,2,29,12,0)),1)
        for args in ((2026,2,29,12,0),(1969,12,31,23,59),(2100,1,1,0,0)):
            with self.assertRaises(ValueError):wall_candidates('UTC',*args)

if __name__=='__main__':unittest.main()
