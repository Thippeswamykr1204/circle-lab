import math
import random
import unittest

from circlelab.ellipse import ellipse_outline, fit_ellipse
from circlelab.fitting import FitStatus
from circlelab.geometry import Ellipse, Point2D
from circlelab.grid import CoordinateMapper
from circlelab.selection_session import SelectionSession

TOL = 1e-5


def sample(ellipse, count, noise=0.0, seed=1, arc=2 * math.pi):
    """Points around ``ellipse`` (a partial arc if ``arc`` < 2*pi), optionally noisy."""
    rng = random.Random(seed)
    cos_a, sin_a = math.cos(ellipse.angle), math.sin(ellipse.angle)
    pts = []
    for i in range(count):
        t = arc * i / count
        ex, ey = ellipse.semi_major * math.cos(t), ellipse.semi_minor * math.sin(t)
        pts.append(Point2D(
            ellipse.center.x + ex * cos_a - ey * sin_a + rng.uniform(-noise, noise),
            ellipse.center.y + ex * sin_a + ey * cos_a + rng.uniform(-noise, noise)))
    return pts


def angle_difference(a, b):
    """Difference between two axis directions, which repeat every pi."""
    return abs((a - b + math.pi / 2) % math.pi - math.pi / 2)


class FitEllipseTests(unittest.TestCase):
    def assert_ellipse(self, result, expected, check_angle=True):
        self.assertTrue(result.ok, result.message)
        got = result.ellipse
        self.assertAlmostEqual(got.center.x, expected.center.x, delta=TOL)
        self.assertAlmostEqual(got.center.y, expected.center.y, delta=TOL)
        self.assertAlmostEqual(got.semi_major, expected.semi_major, delta=TOL)
        self.assertAlmostEqual(got.semi_minor, expected.semi_minor, delta=TOL)
        if check_angle:
            self.assertLess(angle_difference(got.angle, expected.angle), 1e-3)

    def test_horizontal_ellipse(self):
        e = Ellipse(Point2D(10, 10), 6, 3, 0.0)
        self.assert_ellipse(fit_ellipse(sample(e, 12)), e)

    def test_vertical_ellipse(self):
        e = Ellipse(Point2D(10, 10), 6, 3, math.pi / 2)
        self.assert_ellipse(fit_ellipse(sample(e, 12)), e)

    def test_rotated_ellipse(self):
        e = Ellipse(Point2D(9.3, 8.1), 7, 3, math.radians(30))
        result = fit_ellipse(sample(e, 12))
        self.assert_ellipse(result, e)
        self.assertLess(result.rms_error, 1e-6)

    def test_nearly_circular_ellipse(self):
        e = Ellipse(Point2D(9.5, 9.5), 5, 4.9, 0.4)
        self.assert_ellipse(fit_ellipse(sample(e, 16)), e)

    def test_circle_gives_equal_axes(self):
        e = Ellipse(Point2D(9.5, 9.5), 5, 5, 0.0)
        self.assert_ellipse(fit_ellipse(sample(e, 12)), e, check_angle=False)

    def test_lattice_points_on_a_circle(self):
        pts = [Point2D(x, y) for x, y in
               ((15, 10), (10, 15), (5, 10), (10, 5), (13, 14), (7, 6))]
        self.assert_ellipse(fit_ellipse(pts), Ellipse(Point2D(10, 10), 5, 5, 0),
                            check_angle=False)

    def test_exactly_five_points(self):
        e = Ellipse(Point2D(8, 9), 6, 2.5, 0.7)
        self.assert_ellipse(fit_ellipse(sample(e, 5)), e)

    def test_translation_invariance(self):
        e = Ellipse(Point2D(3, 4), 6, 3, 0.5)
        moved = [Point2D(p.x + 1000, p.y - 500) for p in sample(e, 14)]
        self.assert_ellipse(fit_ellipse(moved), Ellipse(Point2D(1003, -496), 6, 3, 0.5))

    def test_random_exact_ellipses(self):
        rng = random.Random(99)
        for _ in range(200):
            a = rng.uniform(3, 9)
            e = Ellipse(Point2D(rng.uniform(5, 14), rng.uniform(5, 14)), a,
                        rng.uniform(1.5, a), rng.uniform(-1.5, 1.5))
            self.assert_ellipse(fit_ellipse(sample(e, rng.randint(6, 24))), e,
                                check_angle=a - e.semi_minor > 0.5)

    def test_noisy_data_recovers_ellipse_closely(self):
        e = Ellipse(Point2D(9.5, 9.5), 7, 3.5, 0.6)
        result = fit_ellipse(sample(e, 30, noise=0.05))
        self.assertTrue(result.ok)
        self.assertAlmostEqual(result.ellipse.semi_major, 7, delta=0.15)
        self.assertAlmostEqual(result.ellipse.semi_minor, 3.5, delta=0.15)
        self.assertLess(result.rms_error, 0.06)

    def test_partial_arc_does_not_crash_and_stays_finite(self):
        e = Ellipse(Point2D(10, 10), 6, 3, 0.5)
        for arc_degrees in (200, 90, 30, 10):
            result = fit_ellipse(sample(e, 10, arc=math.radians(arc_degrees)))
            if result.ok:
                self.assertTrue(math.isfinite(result.ellipse.semi_major))
            else:
                self.assertIs(result.status, FitStatus.DEGENERATE)

    def test_non_elliptical_data_does_not_crash(self):
        hyperbola = [Point2D(x, 1 / x) for x in (0.5, 0.8, 1, 1.5, 2, 3, 4)]
        result = fit_ellipse(hyperbola)
        self.assertIn(result.status, (FitStatus.OK, FitStatus.DEGENERATE))

    def test_fewer_than_five_points_is_rejected(self):
        e = Ellipse(Point2D(10, 10), 6, 3, 0.0)
        for count in range(0, 5):
            result = fit_ellipse(sample(e, count) if count else [])
            self.assertIs(result.status, FitStatus.TOO_FEW_POINTS)

    def test_duplicates_do_not_count_as_distinct_points(self):
        e = Ellipse(Point2D(10, 10), 6, 3, 0.0)
        four = sample(e, 4)
        self.assertIs(fit_ellipse(four + four).status, FitStatus.TOO_FEW_POINTS)

    def test_duplicates_do_not_disturb_a_valid_fit(self):
        e = Ellipse(Point2D(10, 10), 6, 3, 0.3)
        pts = sample(e, 9)
        self.assert_ellipse(fit_ellipse(pts + pts[:4]), e)

    def test_collinear_points_rejected(self):
        pts = [Point2D(i, 2 * i + 1) for i in range(8)]
        self.assertIs(fit_ellipse(pts).status, FitStatus.COLLINEAR)

    def test_non_finite_input_is_degenerate(self):
        e = Ellipse(Point2D(10, 10), 6, 3, 0.0)
        pts = sample(e, 8) + [Point2D(math.nan, 1)]
        self.assertIs(fit_ellipse(pts).status, FitStatus.DEGENERATE)

    def test_failure_results_have_messages_and_no_ellipse(self):
        result = fit_ellipse([])
        self.assertIsNone(result.ellipse)
        self.assertIn("5", result.message)

    def test_repeated_fits_are_deterministic(self):
        pts = sample(Ellipse(Point2D(7, 8), 5, 2, 0.9), 12, noise=0.1)
        self.assertEqual(fit_ellipse(pts), fit_ellipse(pts))


class EllipseOutlineTests(unittest.TestCase):
    def test_outline_points_satisfy_the_ellipse_equation(self):
        e = Ellipse(Point2D(9, 8), 7, 3, math.radians(35))
        cos_a, sin_a = math.cos(e.angle), math.sin(e.angle)
        outline = ellipse_outline(e, 90)
        self.assertEqual(len(outline), 90)
        for p in outline:
            dx, dy = p.x - e.center.x, p.y - e.center.y
            u, w = dx * cos_a + dy * sin_a, -dx * sin_a + dy * cos_a
            self.assertAlmostEqual((u / 7) ** 2 + (w / 3) ** 2, 1.0, places=9)

    def test_outline_touches_the_axis_ends(self):
        e = Ellipse(Point2D(10, 10), 6, 3, 0.0)
        outline = ellipse_outline(e, 4)
        self.assertAlmostEqual(outline[0].x, 16)
        self.assertAlmostEqual(outline[1].y, 13)


class EllipseSessionTests(unittest.TestCase):
    @staticmethod
    def new_session():
        return SelectionSession(CoordinateMapper(640, 640), fit_ellipse)

    @staticmethod
    def click(session, col, row):
        p = session.mapper.grid_to_canvas(col, row)
        session.toggle_at(p.x, p.y)

    def test_fit_with_enough_points(self):
        s = self.new_session()
        for col, row in ((15, 10), (10, 15), (5, 10), (10, 5), (13, 14), (7, 6)):
            self.click(s, col, row)
        result = s.fit()
        self.assertTrue(result.ok)
        self.assertAlmostEqual(result.ellipse.semi_major, 5.0, delta=TOL)

    def test_four_points_report_the_five_point_minimum(self):
        s = self.new_session()
        for col, row in ((15, 10), (10, 15), (5, 10), (10, 5)):
            self.click(s, col, row)
        self.assertIs(s.fit().status, FitStatus.TOO_FEW_POINTS)
        self.assertIn("at least 5", s.status_text)

    def test_clear_and_refit(self):
        s = self.new_session()
        for _ in range(2):
            for col, row in ((15, 10), (10, 15), (5, 10), (10, 5), (13, 14)):
                self.click(s, col, row)
            self.assertTrue(s.fit().ok)
            s.clear()
            self.assertIsNone(s.fit_result)


if __name__ == "__main__":
    unittest.main()