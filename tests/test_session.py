import unittest

from circlelab.grid import CoordinateMapper
from circlelab.session import CircleSession, Phase


def new_session():
    return CircleSession(CoordinateMapper(640, 640))


class SessionTests(unittest.TestCase):
    def test_starts_idle(self):
        session = new_session()
        self.assertIs(session.phase, Phase.IDLE)
        self.assertIsNone(session.circle)
        self.assertIsNone(session.result)

    def test_press_keeps_exact_center_without_snapping(self):
        session = new_session()
        session.press(301.7, 255.3)
        expected = session.mapper.canvas_to_grid(301.7, 255.3)
        self.assertEqual(session.circle.center, expected)
        self.assertNotEqual(expected.x, round(expected.x))

    def test_drag_updates_radius(self):
        session = new_session()
        session.press(320, 320)
        session.drag(320 + 60, 320)
        small = session.circle.radius
        session.drag(320 + 120, 320)
        self.assertAlmostEqual(session.circle.radius, 2 * small)
        self.assertIs(session.phase, Phase.DRAGGING)

    def test_release_rasterizes_and_completes(self):
        session = new_session()
        session.press(320, 320)
        session.drag(320 + 150, 320)
        session.release(320 + 150, 320)
        self.assertIs(session.phase, Phase.COMPLETE)
        self.assertFalse(session.result.is_empty)

    def test_click_without_drag_creates_no_circle(self):
        session = new_session()
        session.press(320, 320)
        session.release(320, 320)
        self.assertIs(session.phase, Phase.IDLE)
        self.assertIsNone(session.circle)

    def test_second_press_resets_previous_result(self):
        session = new_session()
        session.press(320, 320)
        session.release(320 + 150, 320)
        self.assertIsNotNone(session.result)
        session.press(100, 100)
        self.assertIsNone(session.result)
        self.assertIs(session.phase, Phase.DRAGGING)

    def test_drag_and_release_without_press_are_ignored(self):
        session = new_session()
        session.drag(10, 10)
        session.release(10, 10)
        self.assertIs(session.phase, Phase.IDLE)

    def test_circle_is_stored_in_grid_units_so_resize_keeps_it(self):
        session = new_session()
        session.press(320, 320)
        session.release(320 + 150, 320)
        before = session.circle
        session.mapper = CoordinateMapper(1000, 800)
        self.assertEqual(session.circle, before)


if __name__ == "__main__":
    unittest.main()