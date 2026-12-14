"""Extra credit application: select grid points and fit an ellipse through them.

Run from the repository root:  python3 -m circlelab.ellipse_app
"""

import tkinter as tk

from . import config
from .ellipse import ellipse_outline, fit_ellipse
from .grid import CoordinateMapper
from .problem2_app import CIRCLES_TAG, Problem2App
from .selection_session import SelectionSession

INITIAL_MESSAGE = ("Click 5 or more grid points.  G: fit ellipse   C: clear   Esc: quit")


class EllipseApp(Problem2App):
    """Same interaction as Problem 2, but G fits and draws an ellipse."""

    TITLE = "Extra Credit - Best-Fit Ellipse"

    def _create_session(self, mapper: CoordinateMapper) -> SelectionSession:
        return SelectionSession(mapper, fit_ellipse, INITIAL_MESSAGE)

    def _redraw_fit(self) -> None:
        self._view.clear(CIRCLES_TAG)
        result = self._session.fit_result
        if result is None or not result.ok:
            return
        outline = [self._mapper.grid_to_canvas(p.x, p.y)
                   for p in ellipse_outline(result.ellipse)]
        self._view.draw_polygon(outline, config.RED, config.FIT_CIRCLE_WIDTH, CIRCLES_TAG)


def main() -> None:
    root = tk.Tk()
    EllipseApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()