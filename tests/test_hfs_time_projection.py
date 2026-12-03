"""Original integer timestamp controls; no image, xattr or native API mutation."""
import importlib.util
from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("hfs_times", ROOT / "scripts/hfs-time-projection.py")
times = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(times)


class HFSTimeProjectionTests(unittest.TestCase):
    def project(self, values):
        return times.project(values, policy=times.POLICY)

    def test_explicit_policy_and_exact_integer_remainders_preserve_originals(self):
        raw = [1_700_000_000_123_456_789, 0, 999_999_999, 1_000_000_000]
        result = self.project(raw)
        self.assertEqual(raw, result["raw_ns"])
        self.assertEqual(result["hfs_seconds"], [3_782_844_800, 2_082_844_800,
                                                2_082_844_800, 2_082_844_801])
        self.assertEqual(result["remainder_ns"], [123_456_789, 0, 999_999_999, 0])
        self.assertEqual(times.reconstruct(result["hfs_seconds"], result["remainder_ns"]), raw)
        self.assertFalse(result["native_nanosecond_api"])
        self.assertIsNot(result["raw_ns"], raw)

    def test_floor_not_rounding_and_all_four_fields_remain_ordered(self):
        result = self.project([1, 1_999_999_999, 2_000_000_001, 3_999_999_999])
        self.assertEqual(result["hfs_seconds"],
                         [2_082_844_800, 2_082_844_801, 2_082_844_802, 2_082_844_803])
        self.assertEqual(result["remainder_ns"], [1, 999_999_999, 1, 999_999_999])

    def test_last_classic_second_with_fraction_passes_next_nanosecond_refuses(self):
        last = ((1 << 32)-1-2_082_844_800)*1_000_000_000+999_999_999
        result = self.project([last]*4)
        self.assertEqual(result["hfs_seconds"], [(1 << 32)-1]*4)
        self.assertEqual(times.reconstruct(result["hfs_seconds"], result["remainder_ns"]), [last]*4)
        with self.assertRaises(ValueError):
            self.project([last+1]*4)

    def test_policy_must_be_named_and_known(self):
        for policy in (None, True, "", "seconds-only", "expanded-times"):
            with self.subTest(policy=policy), self.assertRaises(ValueError):
                times.project([0]*4, policy=policy)
        with self.assertRaises(ValueError):
            times.project([0]*4)

    def test_shapes_boolean_float_negative_and_oversized_raw_values_refuse(self):
        for values in ([], [0]*3, [0]*5, "0000", [True]*4, [1.0]*4, [-1]*4, [1 << 64]*4):
            with self.subTest(value_type=type(values).__name__), self.assertRaises(ValueError):
                self.project(values)

    def test_reconstruction_rejects_noncanonical_seconds_and_remainders(self):
        valid = [2_082_844_800]*4
        for seconds, remainder in (([True]*4, [0]*4), ([2_082_844_799]*4, [0]*4),
                                   ([1 << 32]*4, [0]*4), (valid, [1_000_000_000]*4),
                                   (valid, [-1]*4), (valid, [0.0]*4), (valid[:3], [0]*4)):
            with self.subTest(seconds_count=len(seconds)), self.assertRaises(ValueError):
                times.reconstruct(seconds, remainder)


if __name__ == "__main__":
    unittest.main()
