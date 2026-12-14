import unittest

from circlelab.grid import CoordinateMapper


class CoordinateMapperTests(unittest.TestCase):
    def test_round_trip(self):
        mapper = CoordinateMapper(640, 640)
        canvas = mapper.grid_to_canvas(7.25, 3.5)
        grid = mapper.canvas_to_grid(canvas.x, canvas.y)
        self.assertAlmostEqual(grid.x, 7.25)
        self.assertAlmostEqual(grid.y, 3.5)

    def test_grid_is_centered_in_non_square_window(self):
        mapper = CoordinateMapper(800, 600)
        first = mapper.grid_to_canvas(0, 0)
        last = mapper.grid_to_canvas(19, 19)
        self.assertAlmostEqual((first.x + last.x) / 2, 400)
        self.assertAlmostEqual((first.y + last.y) / 2, 300)

    def test_spacing_is_uniform_and_positive_in_tiny_window(self):
        mapper = CoordinateMapper(10, 10)
        self.assertGreater(mapper.spacing, 0)

    def test_all_points_count(self):
        self.assertEqual(len(list(CoordinateMapper(640, 640).all_points())), 400)

    def test_length_conversion_round_trip(self):
        mapper = CoordinateMapper(640, 640)
        self.assertAlmostEqual(mapper.length_to_grid(mapper.length_to_canvas(3.2)), 3.2)

    def test_nearest_grid_point_within_pick_radius(self):
        mapper = CoordinateMapper(640, 640)
        target = mapper.grid_to_canvas(6, 11)
        found = mapper.nearest_grid_point(target.x + 4, target.y - 3, 12)
        self.assertEqual((found.col, found.row), (6, 11))

    def test_nearest_grid_point_rejects_far_clicks(self):
        mapper = CoordinateMapper(640, 640)
        between = mapper.grid_to_canvas(6.5, 11.5)
        self.assertIsNone(mapper.nearest_grid_point(between.x, between.y, 12))
        self.assertIsNone(mapper.nearest_grid_point(1, 1, 12))


if __name__ == "__main__":
    unittest.main()