"""Interaction state for Problem 2, independent of any GUI toolkit."""

from typing import Any, Callable, FrozenSet, Iterable, Optional, Set

from . import config
from .fitting import fit_circle
from .geometry import Point2D
from .grid import CoordinateMapper, GridPoint

INITIAL_MESSAGE = "Click grid points to select them.  G: fit circle   C: clear   Esc: quit"


class SelectionSession:
    """Holds the selected grid points and the latest fit result.

    ``fit_function`` maps a list of points to a result object with ``ok`` and
    ``message`` attributes. It defaults to the circle fit; the ellipse program
    passes ``fit_ellipse`` instead.
    """

    def __init__(self, mapper: CoordinateMapper,
                 fit_function: Callable[[Iterable[Point2D]], Any] = fit_circle,
                 initial_message: str = INITIAL_MESSAGE) -> None:
        self.mapper = mapper
        self._fit_function = fit_function
        self._initial_message = initial_message
        self._selected: Set[GridPoint] = set()
        self._fit: Optional[Any] = None
        self._message = initial_message

    @property
    def selected(self) -> FrozenSet[GridPoint]:
        return frozenset(self._selected)

    @property
    def fit_result(self) -> Optional[Any]:
        return self._fit

    @property
    def status_text(self) -> str:
        return self._message

    def toggle_at(self, x: float, y: float) -> bool:
        """Toggle the grid point under a click. Returns False if the click missed.

        Changing the selection discards the fitted circle, because it no longer
        describes the selected points.
        """
        point = self.mapper.nearest_grid_point(x, y, config.PICK_RADIUS_PX)
        if point is None:
            return False
        self._selected.symmetric_difference_update({point})
        self._fit = None
        count = len(self._selected)
        self._message = f"{count} point{'s' if count != 1 else ''} selected."
        return True

    def fit(self) -> Any:
        """Fit a circle to the selected points (the G key)."""
        points = [Point2D(p.col, p.row) for p in self._selected]
        self._fit = self._fit_function(points)
        self._message = self._fit.message
        return self._fit

    def clear(self) -> None:
        """Deselect everything and remove the fitted circle (the C key)."""
        self._selected.clear()
        self._fit = None
        self._message = "Cleared.  " + self._initial_message