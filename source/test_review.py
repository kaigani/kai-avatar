"""Boundary and completeness checks for the four-view photo review."""
import unittest

from verify_review import REQUIRED, passed


class PhotoReviewTest(unittest.TestCase):
    def setUp(self):
        self.rows = [dict(angle=a, build='same', review=f'review-{a}',
                          verdict='PHOTO', confidence=80) for a in REQUIRED]

    def test_inclusive_threshold_and_order(self):
        self.assertEqual(set(REQUIRED), {'-36', '36', '-90', '90'})
        self.assertTrue(passed(self.rows[::-1]))
        self.assertTrue(passed([dict(r, confidence=100) for r in self.rows]))

    def test_opening_and_back_are_outside_the_decision(self):
        extra = [dict(self.rows[0], angle=a, verdict='3D RENDER',
                      review=a, confidence=99) for a in ('start', '180')]
        self.assertTrue(passed(self.rows + extra))
        self.assertFalse(passed(self.rows[1:] + [dict(r, verdict='PHOTO') for r in extra]))

    def test_no_view_can_be_missing_or_repeated(self):
        self.assertFalse(passed([]))
        for i, row in enumerate(self.rows):
            with self.subTest(angle=row['angle']):
                self.assertFalse(passed(self.rows[:i] + self.rows[i + 1:]))
                self.assertFalse(passed(self.rows + [dict(row, review='another')]))

    def test_every_view_must_independently_qualify_on_the_same_build(self):
        for i, row in enumerate(self.rows):
            for change in [dict(confidence=79), dict(confidence=101),
                           dict(verdict='3D RENDER', confidence=99), dict(build='other'),
                           dict(review=self.rows[i - 1]['review']),
                           dict(angle=self.rows[i - 1]['angle'])]:
                with self.subTest(angle=row['angle'], change=change):
                    rows = [dict(r, confidence=100) for r in self.rows]
                    rows[i].update(change)
                    self.assertFalse(passed(rows))


if __name__ == '__main__':
    unittest.main()
