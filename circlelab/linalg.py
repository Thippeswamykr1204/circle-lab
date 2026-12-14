"""Minimal dense linear algebra: Gaussian elimination with partial pivoting."""

import math
from typing import List, Optional, Sequence

from . import config


def solve_linear_system(matrix: Sequence[Sequence[float]],
                        rhs: Sequence[float]) -> Optional[List[float]]:
    """Solve ``matrix @ x = rhs`` for a square system.

    Returns None when the system is singular or numerically too close to singular
    (a pivot smaller than ``SINGULAR_TOLERANCE`` times the largest matrix entry).
    The inputs are not modified.
    """
    n = len(rhs)
    a = [list(map(float, row)) + [float(rhs[i])] for i, row in enumerate(matrix)]
    scale = max((abs(v) for row in matrix for v in row), default=0.0)
    if scale == 0.0:
        return None

    for col in range(n):
        pivot_row = max(range(col, n), key=lambda r: abs(a[r][col]))
        if abs(a[pivot_row][col]) <= config.SINGULAR_TOLERANCE * scale:
            return None
        a[col], a[pivot_row] = a[pivot_row], a[col]
        for row in range(col + 1, n):
            factor = a[row][col] / a[col][col]
            for k in range(col, n + 1):
                a[row][k] -= factor * a[col][k]

    solution = [0.0] * n
    for row in range(n - 1, -1, -1):
        known = sum(a[row][k] * solution[k] for k in range(row + 1, n))
        solution[row] = (a[row][n] - known) / a[row][row]
    return solution


# --- 3x3 eigenvalue helpers (used by the ellipse fit) -------------------------

def _real_cbrt(x: float) -> float:
    return math.copysign(abs(x) ** (1.0 / 3.0), x)


def _cubic_roots(b: float, c: float, d: float) -> List[float]:
    """Approximate real roots of x^3 + b x^2 + c x + d = 0.

    Always returns three candidates. When the cubic has one real root and a complex
    pair (which for our matrices only happens through rounding noise), the pair is
    represented by its real part. Callers polish the candidates with Newton steps.
    """
    shift = -b / 3.0
    p = c - b * b / 3.0
    q = 2.0 * b ** 3 / 27.0 - b * c / 3.0 + d
    if p < 0:
        m = 2.0 * math.sqrt(-p / 3.0)
        arg = 3.0 * q / (p * m)
        if abs(arg) <= 1.0:                       # three real roots
            theta = math.acos(arg) / 3.0
            ts = [m * math.cos(theta - 2.0 * math.pi * k / 3.0) for k in range(3)]
        else:                                     # one real root
            t0 = -math.copysign(1.0, q) * m * math.cosh(math.acosh(abs(arg)) / 3.0)
            ts = [t0, -t0 / 2.0, -t0 / 2.0]
    else:                                         # p >= 0: one real root
        root = math.sqrt(q * q / 4.0 + p ** 3 / 27.0)
        t0 = _real_cbrt(-q / 2.0 + root) + _real_cbrt(-q / 2.0 - root)
        ts = [t0, -t0 / 2.0, -t0 / 2.0]
    return [t + shift for t in ts]


def real_eigenvalues_3x3(matrix: Sequence[Sequence[float]]) -> List[float]:
    """Real eigenvalues (as candidates) of a 3x3 matrix, via its characteristic cubic."""
    m = matrix
    trace = m[0][0] + m[1][1] + m[2][2]
    minors = ((m[0][0] * m[1][1] - m[0][1] * m[1][0])
              + (m[0][0] * m[2][2] - m[0][2] * m[2][0])
              + (m[1][1] * m[2][2] - m[1][2] * m[2][1]))
    det = (m[0][0] * (m[1][1] * m[2][2] - m[1][2] * m[2][1])
           - m[0][1] * (m[1][0] * m[2][2] - m[1][2] * m[2][0])
           + m[0][2] * (m[1][0] * m[2][1] - m[1][1] * m[2][0]))
    b, c, d = -trace, minors, -det
    roots = _cubic_roots(b, c, d)
    polished = []
    for x in roots:
        for _ in range(4):                        # Newton polish
            f = ((x + b) * x + c) * x + d
            df = (3.0 * x + 2.0 * b) * x + c
            if df == 0.0:
                break
            x -= f / df
        polished.append(x)
    return sorted(polished)


def null_vector_3x3(matrix: Sequence[Sequence[float]],
                    eigenvalue: float) -> Optional[List[float]]:
    """Unit vector v with (matrix - eigenvalue*I) v ~ 0, or None if it is not unique.

    At an eigenvalue the matrix has rank 2, so the cross product of two of its rows
    is perpendicular to both and therefore spans the null space.
    """
    rows = [[matrix[i][j] - (eigenvalue if i == j else 0.0) for j in range(3)]
            for i in range(3)]
    scale = max(abs(v) for row in rows for v in row)
    best, best_norm = None, 0.0
    for i, j in ((0, 1), (0, 2), (1, 2)):
        a, b = rows[i], rows[j]
        cross = [a[1] * b[2] - a[2] * b[1],
                 a[2] * b[0] - a[0] * b[2],
                 a[0] * b[1] - a[1] * b[0]]
        norm = math.sqrt(sum(v * v for v in cross))
        if norm > best_norm:
            best, best_norm = cross, norm
    if best is None or best_norm <= 1e-12 * scale * scale:
        return None
    vector = [v / best_norm for v in best]
    # A true null vector is orthogonal to all three rows. Near a repeated eigenvalue the
    # cross product degenerates into noise, so reject vectors that fail this check.
    if max(abs(sum(r * v for r, v in zip(row, vector))) for row in rows) > 1e-9 * scale:
        return None
    return vector