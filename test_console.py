"""Run these three checks with: python test_console.py"""

import unittest

from business_logic.services import ValidationError, check_eligibility, parse_gpa


class ConsoleTests(unittest.TestCase):
    def test_eligible_student(self):
        """A GPA of 3.0 meets the minimum of 3.0 when a seat is open."""
        gpa = parse_gpa("3.0")
        self.assertEqual(gpa, 3.0)
        check_eligibility(gpa, minimum=3.0, remaining=1)

    def test_low_gpa(self):
        """A GPA of 2.5 is below the minimum of 3.0."""
        with self.assertRaises(ValidationError):
            check_eligibility(2.5, minimum=3.0, remaining=1)

    def test_non_numeric_gpa(self):
        """The GPA field rejects letters such as abc."""
        with self.assertRaises(ValidationError):
            parse_gpa("abc")


if __name__ == "__main__":
    unittest.main(verbosity=2)
