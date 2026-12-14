"""Problem 1 logic: pick the grid points that best represent a circle.

Definition used: a grid point is selected when the circle crosses the grid row
or grid column it lies on within half a grid spacing of it. Every selected
point therefore lies within 0.5 grid units (radially) of the circle, and the
union of the row pass and the column pass leaves no gaps on steep or flat arcs.
See docs/ALGORITHMS.md.
"""

import math
from dataclasses import dataclass
from typing import Optional, Set, Tuple

from . import config
from .geometry import Circle, Point2D, distance
from .grid import GridPoint


@dataclass(frozen=True)
class RasterResult:
    """Outcome of rasterizing a circle onto the grid."""
    points: Tuple[GridPoint, ...]
    inner_radius: Optional[float]   # smallest distance from center to a selected point
    outer_radius: Optional[float]   # largest distance from center to a selected point

    @property
    def is_empty(self) -> bool:
        return not self.points


_EMPTY = RasterResult(points=(), inner_radius=None, outer_radius=None)


def _nearest_index(value: float, last_index: int) -> Optional[int]:
    """Round to the nearest grid index, or None if it falls outside the grid."""
    index = math.floor(value + 0.5)
    return index if 0 <= index <= last_index else None


def rasterize_circle(circle: Circle, grid_size: int = config.GRID_SIZE) -> RasterResult:
    """Select the grid points nearest to ``circle`` (given in grid units).

    Runs in O(grid_size) rather than testing every one of the grid_size**2 points.
    Degenerate input (zero, negative or non-finite values) yields an empty result.
    """
    cx, cy, r = circle.center.x, circle.center.y, circle.radius
    if not all(math.isfinite(v) for v in (cx, cy, r)) or r <= 0:
        return _EMPTY

    last = grid_size - 1
    selected: Set[GridPoint] = set()

    # Row pass: where does the circle cross each grid row?
    for row in range(max(0, math.ceil(cy - r)), min(last, math.floor(cy + r)) + 1):
        half_chord = math.sqrt(max(r * r - (row - cy) ** 2, 0.0))
        for x in (cx - half_chord, cx + half_chord):
            col = _nearest_index(x, last)
            if col is not None:
                selected.add(GridPoint(col, row))

    # Column pass: where does the circle cross each grid column?
    for col in range(max(0, math.ceil(cx - r)), min(last, math.floor(cx + r)) + 1):
        half_chord = math.sqrt(max(r * r - (col - cx) ** 2, 0.0))
        for y in (cy - half_chord, cy + half_chord):
            row = _nearest_index(y, last)
            if row is not None:
                selected.add(GridPoint(col, row))

    if not selected:
        return _EMPTY

    ordered = tuple(sorted(selected, key=lambda p: (p.row, p.col)))
    center = Point2D(cx, cy)
    distances = [distance(center, Point2D(p.col, p.row)) for p in ordered]
    return RasterResult(points=ordered,
                        inner_radius=min(distances),
                        outer_radius=max(distances))