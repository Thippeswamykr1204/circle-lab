import unittest

from circlelab.fitting import FitStatus
from circlelab.grid import CoordinateMapper, GridPoint
from circlelab.selection_session import SelectionSession


def new_session():
    return SelectionSession(CoordinateMapper(640, 640))


def click(session, col, row, dx=0.0, dy=0.0):
    p = session.mapper.grid_to_canvas(col, row)
    return session.toggle_at(p.x + dx, p.y + dy)


class SelectionSessionTests(unittest.TestCase):
    def test_click_toggles_point_on_and_off(self):
        s = new_session()
        self.assertTrue(click(s, 4, 7))
        self.assertEqual(s.selected, {GridPoint(4, 7)})
        self.assertTrue(click(s, 4, 7))
        self.assertEqual(s.selected, frozenset())

    def test_click_near_point_selects_it(self):
        s = new_session()
        click(s, 3, 3, dx=5, dy=-4)
        self.assertEqual(s.selected, {GridPoint(3, 3)})

    def test_click_far_from_any_point_is_ignored(self):
        s = new_session()
        p = s.mapper.grid_to_canvas(3.5, 3.5)       # midway between four points
        self.assertFalse(s.toggle_at(p.x, p.y))
        self.assertFalse(s.toggle_at(2, 2))          # outside the grid
        self.assertEqual(s.selected, frozenset())

    def test_fit_with_valid_points(self):
        s = new_session()
        for col, row in ((15, 10), (10, 15), (5, 10), (10, 5)):
            click(s, col, row)
        result = s.fit()
        self.assertTrue(result.ok)
        self.assertAlmostEqual(result.circle.radius, 5.0)
        self.assertIs(s.fit_result, result)

    def test_fit_with_too_few_points_reports_message(self):
        s = new_session()
        click(s, 1, 1)
        click(s, 2, 2)
        self.assertIs(s.fit().status, FitStatus.TOO_FEW_POINTS)
        self.assertIn("at least", s.status_text)

    def test_fit_with_nothing_selected_does_not_crash(self):
        self.assertIs(new_session().fit().status, FitStatus.TOO_FEW_POINTS)

    def test_fit_with_collinear_points_is_rejected(self):
        s = new_session()
        for col in (2, 7, 12):
            click(s, col, 5)
        self.assertIs(s.fit().status, FitStatus.COLLINEAR)

    def test_changing_selection_discards_stale_fit(self):
        s = new_session()
        for col, row in ((15, 10), (10, 15), (5, 10)):
            click(s, col, row)
        s.fit()
        click(s, 10, 5)
        self.assertIsNone(s.fit_result)

    def test_clear_resets_selection_and_fit(self):
        s = new_session()
        for col, row in ((15, 10), (10, 15), (5, 10)):
            click(s, col, row)
        s.fit()
        s.clear()
        self.assertEqual(s.selected, frozenset())
        self.assertIsNone(s.fit_result)

    def test_repeated_fit_after_clear_works(self):
        s = new_session()
        for _ in range(2):
            for col, row in ((15, 10), (10, 15), (5, 10)):
                click(s, col, row)
            self.assertTrue(s.fit().ok)
            s.clear()


if __name__ == "__main__":
    unittest.main()