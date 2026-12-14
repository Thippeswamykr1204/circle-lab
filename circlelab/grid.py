"""Grid layout and the mapping between grid space and canvas space.

Grid space:   continuous units where grid point (col, row) sits at (col, row).
Canvas space: pixels, origin top-left, Y axis pointing down.

All geometry is computed in grid space. Only drawing code ever sees pixels.
"""

import math
from typing import Iterator, NamedTuple, Optional

from . import config
from .geometry import Point2D


class GridPoint(NamedTuple):
    """Logical position of a grid point."""
    col: int
    row: int


class CoordinateMapper:
    """Converts between grid space and canvas space for a given window size.

    The grid is square, uniformly spaced and centered in the window.
    """

    def __init__(self, canvas_width: float, canvas_height: float,
                 grid_size: int = config.GRID_SIZE,
                 margin: float = config.MARGIN_PX) -> None:
        self._grid_size = grid_size
        side = min(canvas_width, canvas_height)
        # Never let the spacing collapse to zero in a tiny window.
        usable = max(side - 2 * margin, float(grid_size - 1))
        self._spacing = usable / (grid_size - 1)
        self._origin_x = (canvas_width - usable) / 2
        self._origin_y = (canvas_height - usable) / 2

    @property
    def grid_size(self) -> int:
        return self._grid_size

    @property
    def spacing(self) -> float:
        """Distance in pixels between neighbouring grid points."""
        return self._spacing

    def grid_to_canvas(self, gx: float, gy: float) -> Point2D:
        return Point2D(self._origin_x + gx * self._spacing,
                       self._origin_y + gy * self._spacing)

    def canvas_to_grid(self, x: float, y: float) -> Point2D:
        return Point2D((x - self._origin_x) / self._spacing,
                       (y - self._origin_y) / self._spacing)

    def length_to_canvas(self, length: float) -> float:
        return length * self._spacing

    def length_to_grid(self, length: float) -> float:
        return length / self._spacing

    def all_points(self) -> Iterator[GridPoint]:
        for row in range(self._grid_size):
            for col in range(self._grid_size):
                yield GridPoint(col, row)

    def nearest_grid_point(self, x: float, y: float,
                           max_distance_px: float) -> Optional[GridPoint]:
        """Grid point nearest to a canvas position, or None if none is close enough.

        The grid is uniform, so rounding gives the nearest point in O(1).
        """
        grid = self.canvas_to_grid(x, y)
        col = math.floor(grid.x + 0.5)
        row = math.floor(grid.y + 0.5)
        if not (0 <= col < self._grid_size and 0 <= row < self._grid_size):
            return None
        snapped = self.grid_to_canvas(col, row)
        if math.hypot(snapped.x - x, snapped.y - y) > max_distance_px:
            return None
        return GridPoint(col, row)