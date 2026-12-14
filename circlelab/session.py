"""Interaction state for Problem 1, independent of any GUI toolkit.

Mouse events arrive in canvas pixels; the circle is stored in grid units, so
window resizes never distort it and the circle center is never snapped.
"""

from enum import Enum
from typing import Optional

from . import config
from .geometry import Circle, Point2D, distance
from .grid import CoordinateMapper
from .rasterizer import RasterResult, rasterize_circle


class Phase(Enum):
    IDLE = "idle"           # nothing drawn
    DRAGGING = "dragging"   # left button held, radius follows the mouse
    COMPLETE = "complete"   # button released, result available


class CircleSession:
    """State machine: press -> drag -> release -> rasterize."""

    def __init__(self, mapper: CoordinateMapper) -> None:
        self.mapper = mapper
        self._phase = Phase.IDLE
        self._center: Optional[Point2D] = None
        self._radius = 0.0
        self._result: Optional[RasterResult] = None

    @property
    def phase(self) -> Phase:
        return self._phase

    @property
    def circle(self) -> Optional[Circle]:
        """The user's circle in grid units, or None when nothing is drawn."""
        if self._center is None:
            return None
        return Circle(self._center, self._radius)

    @property
    def result(self) -> Optional[RasterResult]:
        return self._result

    def reset(self) -> None:
        self._phase = Phase.IDLE
        self._center = None
        self._radius = 0.0
        self._result = None

    def press(self, x: float, y: float) -> None:
        """Left button down: discard the previous circle and fix the new center."""
        self.reset()
        self._center = self.mapper.canvas_to_grid(x, y)
        self._phase = Phase.DRAGGING

    def drag(self, x: float, y: float) -> None:
        """Mouse moved with the left button held: update the radius."""
        if self._phase is Phase.DRAGGING:
            self._radius = self._radius_to(x, y)

    def release(self, x: float, y: float) -> None:
        """Left button up: finalize the radius and rasterize."""
        if self._phase is not Phase.DRAGGING:
            return
        self._radius = self._radius_to(x, y)
        if self.mapper.length_to_canvas(self._radius) < config.MIN_RADIUS_PX:
            self.reset()    # a click without a drag is not a circle
            return
        self._result = rasterize_circle(Circle(self._center, self._radius),
                                        self.mapper.grid_size)
        self._phase = Phase.COMPLETE

    def _radius_to(self, x: float, y: float) -> float:
        return distance(self._center, self.mapper.canvas_to_grid(x, y))