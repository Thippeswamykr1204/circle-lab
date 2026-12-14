"""Problem 2 application: select grid points and fit a circle through them.

Run from the repository root:  python3 -m circlelab.problem2_app
"""

import tkinter as tk

from . import config
from .grid import CoordinateMapper
from .selection_session import SelectionSession
from .ui.view import CanvasView

POINTS_TAG = "points"
CIRCLES_TAG = "circles"


class Problem2App:
    """Wires tkinter events to a SelectionSession and redraws after each change."""

    TITLE = "Problem 2 - Best-Fit Circle"

    def __init__(self, root: tk.Tk) -> None:
        root.title(self.TITLE)
        self._canvas = tk.Canvas(root, width=config.WINDOW_SIZE, height=config.WINDOW_SIZE,
                                 bg=config.BACKGROUND, highlightthickness=0)
        self._status = tk.StringVar()
        status_label = tk.Label(root, textvariable=self._status, anchor="w", padx=8, pady=4)
        status_label.pack(side="bottom", fill="x")
        self._canvas.pack(side="top", fill="both", expand=True)

        self._view = CanvasView(self._canvas)
        self._mapper = CoordinateMapper(config.WINDOW_SIZE, config.WINDOW_SIZE)
        self._session = self._create_session(self._mapper)

        self._canvas.bind("<Configure>", self._on_resize)
        self._canvas.bind("<ButtonPress-1>", self._on_click)
        root.bind("<Key>", self._on_key)
        root.bind("<Escape>", lambda _event: root.destroy())
        self._redraw()

    def _create_session(self, mapper: CoordinateMapper) -> SelectionSession:
        """Hook for subclasses that fit a different shape."""
        return SelectionSession(mapper)

    # ----- event handlers -------------------------------------------------

    def _on_resize(self, event: tk.Event) -> None:
        self._mapper = CoordinateMapper(event.width, event.height)
        self._session.mapper = self._mapper
        self._redraw()

    def _on_click(self, event: tk.Event) -> None:
        if self._session.toggle_at(event.x, event.y):
            self._redraw()

    def _on_key(self, event: tk.Event) -> None:
        key = (event.char or "").lower()
        if key == "g":
            self._session.fit()
        elif key == "c":
            self._session.clear()
        else:
            return
        self._redraw()

    # ----- rendering ------------------------------------------------------

    def _redraw(self) -> None:
        self._redraw_points()
        self._redraw_fit()
        self._status.set(self._session.status_text)

    def _redraw_points(self) -> None:
        self._view.clear(POINTS_TAG)
        selected = self._session.selected
        for point in self._mapper.all_points():
            center = self._mapper.grid_to_canvas(point.col, point.row)
            if point in selected:
                self._view.draw_point(center, config.SELECTED_POINT_RADIUS_PX,
                                      config.BLUE, POINTS_TAG)
            else:
                self._view.draw_point(center, config.GRID_POINT_RADIUS_PX,
                                      config.GRAY, POINTS_TAG)

    def _redraw_fit(self) -> None:
        self._view.clear(CIRCLES_TAG)
        result = self._session.fit_result
        if result is None or not result.ok:
            return
        circle = result.circle
        center = self._mapper.grid_to_canvas(circle.center.x, circle.center.y)
        self._view.draw_circle(center, self._mapper.length_to_canvas(circle.radius),
                               config.RED, config.FIT_CIRCLE_WIDTH, CIRCLES_TAG)


def main() -> None:
    root = tk.Tk()
    Problem2App(root)
    root.mainloop()


if __name__ == "__main__":
    main()