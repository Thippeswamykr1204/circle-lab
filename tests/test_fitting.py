import math
import random
import unittest

from circlelab.fitting import FitStatus, fit_circle
from circlelab.geometry import Point2D


def points_on_circle(cx, cy, r, start_deg, end_deg, count, noise=0.0, seed=7):
    rng = random.Random(seed)
    pts = []
    for i in range(count):
        angle = math.radians(start_deg + (end_deg - start_deg) * i / max(count - 1, 1))
        pts.append(Point2D(cx + r * math.cos(angle) + rng.uniform(-noise, noise),
                           cy + r * math.sin(angle) + rng.uniform(-noise, noise)))
    return pts


def lattice(*pairs):
    return [Point2D(x, y) for x, y in pairs]


class FitCircleTests(unittest.TestCase):
    def assert_circle(self, result, cx, cy, r, places=7):
        self.assertTrue(result.ok, result.message)
        self.assertAlmostEqual(result.circle.center.x, cx, places)
        self.assertAlmostEqual(result.circle.center.y, cy, places)
        self.assertAlmostEqual(result.circle.radius, r, places)

    def test_exact_lattice_points_on_circle(self):
        pts = lattice((15, 10), (10, 15), (5, 10), (10, 5), (13, 14), (7, 6))
        self.assert_circle(fit_circle(pts), 10, 10, 5)

    def test_exactly_three_points(self):
        self.assert_circle(fit_circle(lattice((15, 10), (10, 15), (5, 10))), 10, 10, 5)

    def test_algebraic_only_also_exact_for_clean_data(self):
        pts = points_on_circle(8.5, 9.25, 4.0, 0, 360, 12)
        self.assert_circle(fit_circle(pts, refine=False), 8.5, 9.25, 4.0)

    def test_translation_invariance(self):
        base = points_on_circle(3, 4, 5, 0, 300, 9)
        moved = [Point2D(p.x + 1000, p.y - 500) for p in base]
        result = fit_circle(moved)
        self.assert_circle(result, 1003, -496, 5, places=6)

    def test_zero_one_two_points_are_insufficient(self):
        for pts in ([], lattice((1, 1)), lattice((1, 1), (5, 2))):
            self.assertIs(fit_circle(pts).status, FitStatus.TOO_FEW_POINTS)

    def test_duplicates_do_not_count_as_distinct_points(self):
        pts = lattice((1, 1), (1, 1), (4, 4), (4, 4), (1, 1))
        self.assertIs(fit_circle(pts).status, FitStatus.TOO_FEW_POINTS)

    def test_duplicates_do_not_disturb_a_valid_fit(self):
        pts = lattice((15, 10), (10, 15), (5, 10), (15, 10), (10, 15))
        self.assert_circle(fit_circle(pts), 10, 10, 5)

    def test_three_collinear_points_rejected(self):
        for pts in (lattice((0, 0), (5, 5), (10, 10)),
                    lattice((2, 3), (2, 9), (2, 15)),
                    lattice((1, 4), (8, 4), (19, 4))):
            self.assertIs(fit_circle(pts).status, FitStatus.COLLINEAR)

    def test_many_collinear_points_rejected(self):
        pts = [Point2D(i, 2 * i + 1) for i in range(15)]
        self.assertIs(fit_circle(pts).status, FitStatus.COLLINEAR)

    def test_nearly_collinear_points_are_not_reported_ok(self):
        pts = lattice((0, 0), (10, 1e-9), (19, 0))
        self.assertIsNot(fit_circle(pts).status, FitStatus.OK)

    def test_non_finite_input_is_degenerate(self):
        pts = lattice((0, 0), (5, 5), (10, 3)) + [Point2D(math.nan, 1)]
        self.assertIs(fit_circle(pts).status, FitStatus.DEGENERATE)

    def test_noisy_data_recovers_circle_closely(self):
        pts = points_on_circle(9.5, 9.5, 6.0, 0, 360, 24, noise=0.05)
        result = fit_circle(pts)
        self.assert_circle(result, 9.5, 9.5, 6.0, places=1)
        self.assertLess(result.rms_error, 0.06)

    def test_refinement_never_worse_than_algebraic_on_partial_arc(self):
        pts = points_on_circle(10, 10, 6, 20, 90, 10, noise=0.15)
        algebraic = fit_circle(pts, refine=False)
        refined = fit_circle(pts)
        self.assertTrue(algebraic.ok and refined.ok)
        self.assertLessEqual(refined.rms_error, algebraic.rms_error + 1e-12)

    def test_failure_results_have_messages_and_no_circle(self):
        result = fit_circle([])
        self.assertIsNone(result.circle)
        self.assertTrue(result.message)

    def test_repeated_fits_are_deterministic(self):
        pts = points_on_circle(7, 8, 3, 0, 270, 8, noise=0.1)
        self.assertEqual(fit_circle(pts), fit_circle(pts))


if __name__ == "__main__":
    unittest.main()