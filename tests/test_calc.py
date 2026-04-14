import unittest
from calc import attendance_pct, classes_needed_for_target, compute_sgpa, safe_skips_available


class CalcTests(unittest.TestCase):
    def test_zero_classes_defaults_to_100(self):
        self.assertEqual(attendance_pct(0, 0), 100.0)
        self.assertEqual(safe_skips_available(0, 0), 0)

    def test_recovery_and_skip_buffer(self):
        self.assertEqual(classes_needed_for_target(6, 10, 75.0), 6)
        self.assertEqual(safe_skips_available(18, 20, 75.0), 4)

    def test_sgpa_weighted_average(self):
        res = compute_sgpa([{"credits": 4, "grade": "O"}, {"credits": 3, "grade": "E"}, {"credits": 3, "grade": ""}])
        self.assertEqual(res["graded_credits"], 7.0)
        self.assertEqual(res["sgpa"], 9.57)


if __name__ == "__main__":
    unittest.main()
