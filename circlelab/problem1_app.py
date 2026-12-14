"""Problem 1 application: drag a circle, see the grid points that represent it.

Run from the repository root:  python3 -m circlelab.problem1_app
"""

import tkinter as tk

from . import config
from .grid import CoordinateMapper
from .session import CircleSession, Phase
from .ui.view import CanvasView

POINTS_TAG = "points"
CIRCLES_TAG = "circles"


class Problem1App:
    """Wires tkinter events to a CircleSession and redraws after each change."""

    def __init__(self, root: tk.Tk) -> None:
        root.title("Problem 1 - Circle Rasterization")
        self._canvas = tk.Canvas(root, width=config.WINDOW_SIZE, height=config.WINDOW_SIZE,
                                 bg=config.BACKGROUND, highlightthickness=0)
        self._canvas.pack(fill="both", expand=True)
        self._view = CanvasView(self._canvas)
        self._mapper = CoordinateMapper(config.WINDOW_SIZE, config.WINDOW_SIZE)
        self._session = CircleSession(self._mapper)

        self._canvas.bind("<Configure>", self._on_resize)
        self._canvas.bind("<ButtonPress-1>", self._on_press)
        self._canvas.bind("<B1-Motion>", self._on_drag)
        self._canvas.bind("<ButtonRelease-1>", self._on_release)
        root.bind("<Escape>", lambda _event: root.destroy())
        self._redraw_points()

    # ----- event handlers -------------------------------------------------

    def _on_resize(self, event: tk.Event) -> None:
        self._mapper = CoordinateMapper(event.width, event.height)
        self._session.mapper = self._mapper
        self._redraw_points()
        self._redraw_circles()

    def _on_press(self, event: tk.Event) -> None:
        self._session.press(event.x, event.y)
        self._redraw_points()       # grid returns to its original gray state
        self._redraw_circles()

    def _on_drag(self, event: tk.Event) -> None:
        self._session.drag(event.x, event.y)
        self._redraw_circles()

    def _on_release(self, event: tk.Event) -> None:
        self._session.release(event.x, event.y)
        self._redraw_points()
        self._redraw_circles()

    # ----- rendering ------------------------------------------------------

    def _redraw_points(self) -> None:
        """Draw all grid points; selected ones are blue and larger."""
        self._view.clear(POINTS_TAG)
        result = self._session.result
        selected = set(result.points) if result else set()
        for point in self._mapper.all_points():
            center = self._mapper.grid_to_canvas(point.col, point.row)
            if point in selected:
                self._view.draw_point(center, config.SELECTED_POINT_RADIUS_PX,
                                      config.BLUE, POINTS_TAG)
            else:
                self._view.draw_point(center, config.GRID_POINT_RADIUS_PX,
                                      config.GRAY, POINTS_TAG)

    def _redraw_circles(self) -> None:
        """Draw the dashed preview while dragging, or the three final circles."""
        self._view.clear(CIRCLES_TAG)
        circle = self._session.circle
        if circle is None:
            return
        center = self._mapper.grid_to_canvas(circle.center.x, circle.center.y)
        radius_px = self._mapper.length_to_canvas(circle.radius)

        if self._session.phase is Phase.DRAGGING:
            self._view.draw_circle(center, radius_px, config.BLUE,
                                   config.PREVIEW_CIRCLE_WIDTH, CIRCLES_TAG,
                                   dash=config.PREVIEW_DASH)
            return

        self._view.draw_circle(center, radius_px, config.BLUE,
                               config.ORIGINAL_CIRCLE_WIDTH, CIRCLES_TAG)
        result = self._session.result
        if result and not result.is_empty:
            for bound in (result.inner_radius, result.outer_radius):
                self._view.draw_circle(center, self._mapper.length_to_canvas(bound),
                                       config.RED, config.BOUND_CIRCLE_WIDTH, CIRCLES_TAG)


def main() -> None:
    root = tk.Tk()
    Problem1App(root)
    root.mainloop()


if __name__ == "__main__":
    main()