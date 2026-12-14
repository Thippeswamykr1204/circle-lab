"""Problem 2 logic: best-fit circle through a set of points.

Pipeline (see docs/ALGORITHMS.md):
  1. Validate input and discard duplicate points.
  2. Shift the data to its centroid for numerical conditioning.
  3. Algebraic least squares (Kasa): solve a 3x3 normal-equation system.
  4. Refine with Gauss-Newton to minimize true geometric distance.
  5. Validate the result and shift back.

This module never touches a GUI toolkit.
"""

import math
from dataclasses import dataclass
from enum import Enum
from typing import Iterable, List, Optional, Sequence, Tuple

from . import config
from .geometry import Circle, Point2D
from .linalg import solve_linear_system


class FitStatus(Enum):
    OK = "ok"
    TOO_FEW_POINTS = "too_few_points"
    COLLINEAR = "collinear"
    DEGENERATE = "degenerate"


@dataclass(frozen=True)
class FitResult:
    """Outcome of a circle fit. ``circle`` and ``rms_error`` are set only when OK."""
    status: FitStatus
    circle: Optional[Circle] = None
    rms_error: Optional[float] = None   # root-mean-square of |distance to center - radius|

    @property
    def ok(self) -> bool:
        return self.status is FitStatus.OK

    @property
    def message(self) -> str:
        if self.ok:
            c = self.circle
            return (f"Best-fit circle: center ({c.center.x:.2f}, {c.center.y:.2f}), "
                    f"radius {c.radius:.2f}, rms error {self.rms_error:.3f}")
        return _FAILURE_MESSAGES[self.status]


_FAILURE_MESSAGES = {
    FitStatus.TOO_FEW_POINTS:
        f"Select at least {config.MIN_FIT_POINTS} distinct points to fit a circle.",
    FitStatus.COLLINEAR:
        "The selected points lie on a straight line; no circle fits them.",
    FitStatus.DEGENERATE:
        "The selected points do not define a stable circle.",
}


def fit_circle(points: Iterable[Point2D], refine: bool = True) -> FitResult:
    """Fit a circle to ``points`` in the least-squares sense.

    ``refine=False`` returns the plain algebraic fit (useful for comparison).
    """
    distinct = _distinct(list(points))
    if distinct is None:
        return FitResult(FitStatus.DEGENERATE)
    if len(distinct) < config.MIN_FIT_POINTS:
        return FitResult(FitStatus.TOO_FEW_POINTS)

    mean_x = sum(p.x for p in distinct) / len(distinct)
    mean_y = sum(p.y for p in distinct) / len(distinct)
    u = [p.x - mean_x for p in distinct]
    v = [p.y - mean_y for p in distinct]

    suu = sum(a * a for a in u)
    svv = sum(b * b for b in v)
    suv = sum(a * b for a, b in zip(u, v))
    scale = suu + svv
    if suu * svv - suv * suv <= config.COLLINEARITY_TOLERANCE * scale * scale:
        return FitResult(FitStatus.COLLINEAR)

    params = _algebraic_fit(u, v)
    if params is None:
        return FitResult(FitStatus.DEGENERATE)
    if refine:
        params = _refine(u, v, *params)

    a, b, r = params
    extent = max(math.hypot(x, y) for x, y in zip(u, v))
    if not all(map(math.isfinite, params)) or r <= 0 or r > config.MAX_RADIUS_TO_EXTENT * extent:
        return FitResult(FitStatus.DEGENERATE)

    rms = math.sqrt(_sum_squared_residuals(u, v, a, b, r) / len(u))
    circle = Circle(Point2D(a + mean_x, b + mean_y), r)
    return FitResult(FitStatus.OK, circle, rms)


def _distinct(points: Sequence[Point2D]) -> Optional[List[Point2D]]:
    """Drop exact duplicates; return None if any coordinate is not finite."""
    if not all(math.isfinite(p.x) and math.isfinite(p.y) for p in points):
        return None
    return list(dict.fromkeys(points))


def _algebraic_fit(u: Sequence[float], v: Sequence[float]) -> Optional[Tuple[float, float, float]]:
    """Kasa fit: minimize sum (u^2 + v^2 + A u + B v + C)^2.

    Setting the gradient to zero gives a 3x3 linear system in (A, B, C).
    Returns (center_u, center_v, radius), or None if the system is singular or
    the implied radius squared is not positive.
    """
    n = len(u)
    z = [a * a + b * b for a, b in zip(u, v)]
    matrix = [
        [sum(a * a for a in u), sum(a * b for a, b in zip(u, v)), sum(u)],
        [sum(a * b for a, b in zip(u, v)), sum(b * b for b in v), sum(v)],
        [sum(u), sum(v), float(n)],
    ]
    rhs = [-sum(a * q for a, q in zip(u, z)),
           -sum(b * q for b, q in zip(v, z)),
           -sum(z)]
    solution = solve_linear_system(matrix, rhs)
    if solution is None:
        return None
    big_a, big_b, big_c = solution
    radius_squared = (big_a * big_a + big_b * big_b) / 4.0 - big_c
    if not math.isfinite(radius_squared) or radius_squared <= 0:
        return None
    return -big_a / 2.0, -big_b / 2.0, math.sqrt(radius_squared)


def _sum_squared_residuals(u: Sequence[float], v: Sequence[float],
                           a: float, b: float, r: float) -> float:
    return sum((math.hypot(x - a, y - b) - r) ** 2 for x, y in zip(u, v))


def _refine(u: Sequence[float], v: Sequence[float],
            a: float, b: float, r: float) -> Tuple[float, float, float]:
    """Gauss-Newton on residuals d_i - r, with step halving so the error never grows."""
    best = _sum_squared_residuals(u, v, a, b, r)
    for _ in range(config.MAX_REFINE_ITERATIONS):
        jtj = [[0.0] * 3 for _ in range(3)]
        jtr = [0.0] * 3
        for x, y in zip(u, v):
            dx, dy = x - a, y - b
            d = math.hypot(dx, dy)
            if d < 1e-12:               # point at the center: gradient undefined
                return a, b, r
            row = (-dx / d, -dy / d, -1.0)
            residual = d - r
            for i in range(3):
                jtr[i] += row[i] * residual
                for j in range(3):
                    jtj[i][j] += row[i] * row[j]
        step = solve_linear_system(jtj, [-g for g in jtr])
        if step is None:
            break

        factor, accepted = 1.0, False
        for _ in range(10):
            na, nb, nr = a + factor * step[0], b + factor * step[1], r + factor * step[2]
            error = _sum_squared_residuals(u, v, na, nb, nr)
            if nr > 0 and math.isfinite(error) and error < best:
                a, b, r, best, accepted = na, nb, nr, error, True
                break
            factor /= 2.0
        if not accepted or max(abs(s) for s in step) * factor < 1e-12:
            break
    return a, b, r