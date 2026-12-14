"""Small geometry value types shared by every module."""

import math
from dataclasses import dataclass


@dataclass(frozen=True)
class Point2D:
    """A point in a continuous 2D space (grid units or pixels)."""
    x: float
    y: float


@dataclass(frozen=True)
class Circle:
    """A circle described by its center and radius."""
    center: Point2D
    radius: float


def distance(a: Point2D, b: Point2D) -> float:
    """Euclidean distance between two points."""
    return math.hypot(a.x - b.x, a.y - b.y)


@dataclass(frozen=True)
class Ellipse:
    """An ellipse: center, semi-axes and the angle (radians) of the major axis."""
    center: Point2D
    semi_major: float
    semi_minor: float
    angle: float