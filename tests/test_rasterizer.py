import math
import random
import unittest

from circlelab.geometry import Circle, Point2D
from circlelab.grid import GridPoint
from circlelab.rasterizer import rasterize_circle


def make_circle(cx, cy, r):
    return Circle(Point2D(cx, cy), r)


class RasterizerTests(unittest.TestCase):
    def test_degenerate_inputs_give_empty_result(self):
        for radius in (0.0, -3.0, math.nan, math.inf):
            result = rasterize_circle(make_circle(10, 10, radius))
            self.assertTrue(result.is_empty)
            self.assertIsNone(result.inner_radius)
            self.assertIsNone(result.outer_radius)

    def test_non_finite_center_gives_empty_result(self):
        self.assertTrue(rasterize_circle(make_circle(math.nan, 5, 3)).is_empty)

    def test_exact_lattice_points_are_selected(self):
        result = rasterize_circle(make_circle(10, 10, 5))
        selected = set(result.points)
        for point in (GridPoint(15, 10), GridPoint(5, 10), GridPoint(10, 15),
                      GridPoint(10, 5), GridPoint(13, 14), GridPoint(7, 6)):
            self.assertIn(point, selected)
        # Bounds stay within half a grid spacing of the true radius.
        self.assertGreaterEqual(result.inner_radius, 5.0 - 0.5)
        self.assertLessEqual(result.outer_radius, 5.0 + 0.5)

    def test_every_selected_point_is_within_half_spacing_of_circle(self):
        rng = random.Random(1234)
        for _ in range(300):
            circle = make_circle(rng.uniform(0, 19), rng.uniform(0, 19), rng.uniform(0.5, 12))
            result = rasterize_circle(circle)
            for p in result.points:
                d = math.hypot(p.col - circle.center.x, p.row - circle.center.y)
                self.assertLessEqual(abs(d - circle.radius), 0.5 + 1e-9)

    def test_inner_and_outer_match_min_and_max_distance(self):
        circle = make_circle(9.3, 8.7, 6.2)
        result = rasterize_circle(circle)
        distances = [math.hypot(p.col - 9.3, p.row - 8.7) for p in result.points]
        self.assertAlmostEqual(result.inner_radius, min(distances))
        self.assertAlmostEqual(result.outer_radius, max(distances))
        self.assertLessEqual(result.inner_radius, result.outer_radius)

    def test_result_is_mirror_symmetric_for_centered_circle(self):
        result = rasterize_circle(make_circle(9.5, 9.5, 6))
        selected = set(result.points)
        mirrored = {GridPoint(19 - p.col, p.row) for p in selected}
        self.assertEqual(selected, mirrored)

    def test_ring_has_no_gaps(self):
        result = rasterize_circle(make_circle(9.5, 9.5, 8))
        selected = set(result.points)
        for p in selected:
            neighbours = sum(1 for dc in (-1, 0, 1) for dr in (-1, 0, 1)
                             if (dc or dr) and GridPoint(p.col + dc, p.row + dr) in selected)
            self.assertGreaterEqual(neighbours, 2)

    def test_does_not_select_interior_points(self):
        result = rasterize_circle(make_circle(9.5, 9.5, 8))
        self.assertNotIn(GridPoint(9, 9), set(result.points))
        self.assertLess(len(result.points), 400 // 2)

    def test_circle_partly_outside_grid_stays_in_bounds(self):
        result = rasterize_circle(make_circle(-2, 10, 8))
        self.assertFalse(result.is_empty)
        for p in result.points:
            self.assertTrue(0 <= p.col <= 19 and 0 <= p.row <= 19)

    def test_circle_far_from_grid_is_empty(self):
        self.assertTrue(rasterize_circle(make_circle(100, 100, 5)).is_empty)

    def test_tiny_circle_between_points_does_not_crash(self):
        result = rasterize_circle(make_circle(9.5, 9.5, 0.2))
        self.assertTrue(result.is_empty)

    def test_circle_enclosing_whole_grid_is_empty(self):
        self.assertTrue(rasterize_circle(make_circle(9.5, 9.5, 100)).is_empty)

    def test_points_are_sorted_and_unique(self):
        result = rasterize_circle(make_circle(9.5, 9.5, 7))
        keys = [(p.row, p.col) for p in result.points]
        self.assertEqual(keys, sorted(set(keys)))


if __name__ == "__main__":
    unittest.main()