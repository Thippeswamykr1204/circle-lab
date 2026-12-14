"""Extra credit: best-fit ellipse through a set of points.

Uses the numerically stable direct least-squares method of Halir and Flusser,
a refinement of Fitzgibbon's method. It always returns a real ellipse, never a
hyperbola or parabola, because the constraint 4ac - b^2 = 1 is built in.

Pipeline (see docs/ALGORITHMS.md):
  1. Validate input, drop duplicates, require 5 distinct non-collinear points.
  2. Center the data and scale it to unit rms radius.
  3. Build the scatter blocks S1, S2, S3 and reduce the 6x6 constrained problem
     to the eigenproblem of a 3x3 matrix.
  4. Pick the eigenvector that satisfies 4ac - b^2 > 0.
  5. Convert the conic coefficients to center, semi-axes and rotation angle.

This module never touches a GUI toolkit.
"""

import math
from dataclasses import dataclass
from typing import Iterable, List, Optional, Sequence

from . import config
from .fitting import FitStatus
from .geometry import Ellipse, Point2D
from .linalg import null_vector_3x3, real_eigenvalues_3x3, solve_linear_system


@dataclass(frozen=True)
class EllipseFitResult:
    """Outcome of an ellipse fit. ``ellipse`` and ``rms_error`` are set only when OK."""
    status: FitStatus
    ellipse: Optional[Ellipse] = None
    rms_error: Optional[float] = None   # rms approximate orthogonal distance (Sampson)

    @property
    def ok(self) -> bool:
        return self.status is FitStatus.OK

    @property
    def message(self) -> str:
        if self.ok:
            e = self.ellipse
            return (f"Best-fit ellipse: center ({e.center.x:.2f}, {e.center.y:.2f}), "
                    f"semi-axes {e.semi_major:.2f} and {e.semi_minor:.2f}, "
                    f"angle {math.degrees(e.angle):.1f} deg, rms error {self.rms_error:.3f}")
        return _FAILURE_MESSAGES[self.status]


_FAILURE_MESSAGES = {
    FitStatus.TOO_FEW_POINTS:
        f"Select at least {config.MIN_ELLIPSE_POINTS} distinct points to fit an ellipse.",
    FitStatus.COLLINEAR:
        "The selected points lie on a straight line; no ellipse fits them.",
    FitStatus.DEGENERATE:
        "The selected points do not define a stable ellipse.",
}


def fit_ellipse(points: Iterable[Point2D]) -> EllipseFitResult:
    """Fit an ellipse to ``points`` in the least-squares sense."""
    pts = list(points)
    if not all(math.isfinite(p.x) and math.isfinite(p.y) for p in pts):
        return EllipseFitResult(FitStatus.DEGENERATE)
    distinct = list(dict.fromkeys(pts))
    if len(distinct) < config.MIN_ELLIPSE_POINTS:
        return EllipseFitResult(FitStatus.TOO_FEW_POINTS)

    n = len(distinct)
    mean_x = sum(p.x for p in distinct) / n
    mean_y = sum(p.y for p in distinct) / n
    u = [p.x - mean_x for p in distinct]
    v = [p.y - mean_y for p in distinct]

    suu = sum(a * a for a in u)
    svv = sum(b * b for b in v)
    suv = sum(a * b for a, b in zip(u, v))
    scatter = suu + svv
    if suu * svv - suv * suv <= config.COLLINEARITY_TOLERANCE * scatter * scatter:
        return EllipseFitResult(FitStatus.COLLINEAR)

    scale = math.sqrt(scatter / n)                 # rms radius, for conditioning
    x = [a / scale for a in u]
    y = [b / scale for b in v]

    conic = _direct_ellipse_fit(x, y)
    if conic is None:
        return EllipseFitResult(FitStatus.DEGENERATE)
    normalized = _conic_to_ellipse(*conic)
    if normalized is None:
        return EllipseFitResult(FitStatus.DEGENERATE)

    cx, cy, semi_major, semi_minor, angle = normalized
    ellipse = Ellipse(Point2D(cx * scale + mean_x, cy * scale + mean_y),
                      semi_major * scale, semi_minor * scale, angle)

    extent = max(math.hypot(a, b) for a, b in zip(u, v))
    values = (ellipse.center.x, ellipse.center.y, ellipse.semi_major, ellipse.semi_minor)
    if (not all(map(math.isfinite, values)) or ellipse.semi_minor <= 0
            or ellipse.semi_major > config.MAX_RADIUS_TO_EXTENT * extent):
        return EllipseFitResult(FitStatus.DEGENERATE)

    return EllipseFitResult(FitStatus.OK, ellipse, _rms_distance(ellipse, distinct))


def ellipse_outline(ellipse: Ellipse, segments: int = config.ELLIPSE_SEGMENTS) -> List[Point2D]:
    """Points around the ellipse, in order, for drawing it as a closed polygon."""
    cos_a, sin_a = math.cos(ellipse.angle), math.sin(ellipse.angle)
    outline = []
    for i in range(segments):
        t = 2.0 * math.pi * i / segments
        ex, ey = ellipse.semi_major * math.cos(t), ellipse.semi_minor * math.sin(t)
        outline.append(Point2D(ellipse.center.x + ex * cos_a - ey * sin_a,
                               ellipse.center.y + ex * sin_a + ey * cos_a))
    return outline


# --- internals ---------------------------------------------------------------

def _direct_ellipse_fit(x: Sequence[float], y: Sequence[float]) -> Optional[List[float]]:
    """Halir-Flusser fit on normalized data. Returns conic coefficients (A..F) or None.

    Conic: A x^2 + B xy + C y^2 + D x + E y + F = 0, with the ellipse constraint
    4AC - B^2 > 0. The 6-parameter problem splits into a quadratic part a1 = (A,B,C)
    and a linear part a2 = (D,E,F); a2 follows from a1, and a1 is an eigenvector of
    a 3x3 matrix.
    """
    d1 = [(a * a, a * b, b * b) for a, b in zip(x, y)]
    d2 = [(a, b, 1.0) for a, b in zip(x, y)]

    def gram(p: Sequence[Sequence[float]], q: Sequence[Sequence[float]]) -> List[List[float]]:
        return [[sum(row_p[i] * row_q[j] for row_p, row_q in zip(p, q)) for j in range(3)]
                for i in range(3)]

    s1, s2, s3 = gram(d1, d1), gram(d1, d2), gram(d2, d2)
    s2_t = [[s2[j][i] for j in range(3)] for i in range(3)]

    # T = -S3^-1 S2^T, solved column by column.
    columns = []
    for j in range(3):
        column = solve_linear_system(s3, [-s2_t[i][j] for i in range(3)])
        if column is None:
            return None
        columns.append(column)
    t = [[columns[j][i] for j in range(3)] for i in range(3)]

    # M = S1 + S2 T, then premultiply by the inverse of the constraint matrix.
    m = [[s1[i][j] + sum(s2[i][k] * t[k][j] for k in range(3)) for j in range(3)]
         for i in range(3)]
    reduced = [[m[2][j] / 2.0 for j in range(3)],
               [-m[1][j] for j in range(3)],
               [m[0][j] / 2.0 for j in range(3)]]

    # M is positive semi-definite, so the ellipse solution belongs to the largest
    # eigenvalue of C1^-1 M (it is the only one whose eigenvector has 4ac - b^2 > 0).
    # Try eigenvalues from largest to smallest and take the first valid eigenvector.
    for eigenvalue in sorted(real_eigenvalues_3x3(reduced), reverse=True):
        a1 = null_vector_3x3(reduced, eigenvalue)
        if a1 is None:
            continue
        if 4.0 * a1[0] * a1[2] - a1[1] ** 2 > config.ELLIPSE_VALIDITY_TOLERANCE:
            a2 = [sum(t[i][k] * a1[k] for k in range(3)) for i in range(3)]
            return a1 + a2
    return None


def _conic_to_ellipse(a: float, b: float, c: float, d: float, e: float, f: float):
    """Convert conic coefficients to (cx, cy, semi_major, semi_minor, angle), or None."""
    det = 4.0 * a * c - b * b
    if det <= 0:
        return None
    cx = (b * e - 2.0 * c * d) / det                 # solves the gradient = 0 equations
    cy = (b * d - 2.0 * a * e) / det
    f0 = f + (d * cx + e * cy) / 2.0                 # conic value at the center

    mean = (a + c) / 2.0
    spread = math.hypot((a - c) / 2.0, b / 2.0)
    mu_high, mu_low = mean + spread, mean - spread   # eigenvalues of the quadratic form
    if mu_high * mu_low <= 0 or f0 * mu_high >= 0:
        return None                                  # not a real ellipse
    theta = 0.5 * math.atan2(b, a - c)               # direction of the larger eigenvalue
    along_theta = math.sqrt(-f0 / mu_high)           # shorter semi-axis lies along theta
    across = math.sqrt(-f0 / mu_low)
    if across >= along_theta:
        semi_major, semi_minor, angle = across, along_theta, theta + math.pi / 2.0
    else:
        semi_major, semi_minor, angle = along_theta, across, theta
    angle = (angle + math.pi / 2.0) % math.pi - math.pi / 2.0   # into [-pi/2, pi/2)
    return cx, cy, semi_major, semi_minor, angle


def _rms_distance(ellipse: Ellipse, points: Sequence[Point2D]) -> float:
    """Root-mean-square Sampson distance, a first-order estimate of orthogonal distance."""
    cos_a, sin_a = math.cos(ellipse.angle), math.sin(ellipse.angle)
    a2, b2 = ellipse.semi_major ** 2, ellipse.semi_minor ** 2
    total = 0.0
    for p in points:
        dx, dy = p.x - ellipse.center.x, p.y - ellipse.center.y
        u = dx * cos_a + dy * sin_a
        w = -dx * sin_a + dy * cos_a
        residual = u * u / a2 + w * w / b2 - 1.0
        gradient = 2.0 * math.hypot(u / a2, w / b2)
        distance = abs(residual) / gradient if gradient > 1e-12 else ellipse.semi_minor
        total += distance * distance
    return math.sqrt(total / len(points))