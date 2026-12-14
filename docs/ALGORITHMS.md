# Problem 1 - Circle Rasterization

## Coordinate spaces

Mouse positions arrive in pixels. `CoordinateMapper` converts them to grid units,
where grid point (col, row) sits at (col, row) and the spacing is 1. The circle is
stored and rasterized in grid units and converted back to pixels only for drawing,
so a window resize cannot distort the result. The center is never snapped.

## Radius

On press the center is stored. While dragging, the radius is the Euclidean distance
from the center to the mouse, kept as a float:

    r = sqrt((x2 - x1)^2 + (y2 - y1)^2)

A release closer than `MIN_RADIUS_PX` to the center is treated as a click and
creates no circle.

## Selecting the points

The brief does not fix a tolerance, so the strategy is defined here:

1. Row pass. For each grid row within the circle's vertical extent, solve for the
   two x values where the circle crosses that row:
   `x = cx +/- sqrt(r^2 - (row - cy)^2)`. Round each to the nearest column and
   select that point if the column exists.
2. Column pass. Do the same for each grid column, solving for y.
3. The selection is the union of both passes.

Why both passes: on flat parts of the circle the row pass produces long gaps
between points, and on steep parts the column pass does. The union is a
connected ring without gaps.

Guarantee: each selected point is within 0.5 grid units of a crossing point on the
circle, so its radial error `|d - r|` is at most 0.5. Interior points are never
selected.

Complexity: O(N) for an N x N grid (at most 4N candidates), against O(N^2) for
testing every point.

## Inner and outer circles

Let `d_i` be the distance from the original center to each selected point.

    inner radius = min(d_i)        outer radius = max(d_i)

Both circles share the original center. With no selected points they are not drawn.

## Edge cases

| Case | Behavior |
|---|---|
| Radius zero, negative or non-finite | Empty result |
| Click without drag | Treated as no circle |
| Circle partly outside the grid | Only crossings inside the grid are selected |
| Circle entirely outside or enclosing the grid | Empty result |
| Radius smaller than spacing, centered between points | Empty result |


# Problem 2 - Best-Fit Circle

## Selecting points

A click selects the grid point nearest to it only if the click is within
`PICK_RADIUS_PX` of that point. Because the grid is uniform, the nearest point is
found by rounding the click's grid coordinates (O(1)) instead of scanning all 400.
Clicking a selected point deselects it.

## Fitting

`fit_circle` takes the selected points in grid units and runs these steps.

1. **Validate.** Reject non-finite coordinates. Drop exact duplicates. Fewer than 3
   distinct points means the fit is rejected as `TOO_FEW_POINTS`.
2. **Center the data.** Subtract the centroid from every point. This keeps the
   normal equations well conditioned and makes the fit independent of position.
3. **Collinearity test.** With u, v the centered coordinates, compute
   `det = Suu*Svv - Suv^2` and compare it with `(Suu + Svv)^2`. A normalized value
   below `COLLINEARITY_TOLERANCE` means the points lie on a line (`COLLINEAR`).
4. **Algebraic least squares (Kasa).** A circle satisfies
   `u^2 + v^2 + A u + B v + C = 0`. Minimizing the sum of squared left-hand sides
   over all points gives a 3 x 3 linear system:

       | Suu  Suv  Su |   | A |       | Su(u^2+v^2) |
       | Suv  Svv  Sv | * | B | = -   | Sv(u^2+v^2) |
       | Su   Sv   n  |   | C |       | S(u^2+v^2)  |

   It is solved by Gaussian elimination with partial pivoting (`linalg.py`), which
   reports a singular system instead of dividing by a tiny pivot. Then
   `a = -A/2`, `b = -B/2`, `r^2 = (A^2 + B^2)/4 - C`; `r^2` must be positive.
5. **Geometric refinement.** The algebraic fit minimizes an algebraic error, which
   is biased toward smaller circles on partial arcs. A few Gauss-Newton iterations
   on the true residuals `d_i - r` (where `d_i` is the distance of point i from the
   center) correct this. Each step is halved until the error decreases, so the
   refinement can never make the fit worse than the algebraic result.
6. **Final checks.** The center and radius must be finite and `r > 0`, and `r` must
   not exceed `MAX_RADIUS_TO_EXTENT` times the spread of the data; otherwise the
   fit is `DEGENERATE`. The reported rms error is the root-mean-square of
   `d_i - r`. The center is shifted back by the centroid.

Complexity: O(n) to accumulate sums, plus constant-size 3 x 3 solves per iteration
(at most 25 iterations).

## Invalid input handling

| Input | Result |
|---|---|
| No points, one point, two points | `TOO_FEW_POINTS`, message in the status bar |
| Repeated points | Duplicates ignored; fewer than 3 distinct points is rejected |
| Collinear points | `COLLINEAR`, no circle drawn |
| Nearly collinear, NaN or Inf values, huge radius | `DEGENERATE`, no circle drawn |
| Valid points | Circle drawn in red, rms error shown |

## Verification

Unit tests cover exact circles, translation invariance, noisy and partial-arc data,
and each rejection case. The refined fit was also compared with scipy's
least-squares optimizer on 300 random noisy fits; the rms errors agreed to about
1e-16. scipy is a development-time check only and is not used by the program.


# Extra credit - Best-Fit Ellipse

## Conic model

A general ellipse is a conic `A x^2 + B xy + C y^2 + D x + E y + F = 0` with
`4AC - B^2 > 0`. Minimizing the algebraic error over all points without that
constraint can return a hyperbola or parabola. The direct least-squares method of
Fitzgibbon, in the numerically stable form of Halir and Flusser, builds the
constraint `4AC - B^2 = 1` into the problem so the answer is always an ellipse.

## Fitting

1. **Validate.** Reject non-finite coordinates, drop duplicates, require at least 5
   distinct points (`TOO_FEW_POINTS`) and reject collinear points (`COLLINEAR`).
2. **Normalize.** Subtract the centroid and divide by the rms radius so the
   scatter matrices are well conditioned.
3. **Split the parameters.** With the design blocks `D1 = [x^2, xy, y^2]` and
   `D2 = [x, y, 1]`, form `S1 = D1'D1`, `S2 = D1'D2`, `S3 = D2'D2`. The linear
   part follows from the quadratic part `a1 = (A, B, C)` as `a2 = T a1` with
   `T = -S3^-1 S2'`, solved with the Gaussian elimination routine.
4. **Reduce to a 3 x 3 eigenproblem.** With `M = S1 + S2 T` and the constraint
   matrix `C1 = [[0,0,2],[0,-1,0],[2,0,0]]`, `a1` is an eigenvector of `C1^-1 M`.
5. **Solve the eigenproblem without a library.** The eigenvalues are the roots of
   the characteristic cubic (trigonometric or Cardano form, polished with Newton
   steps). The eigenvector for each root is the cross product of two rows of
   `(matrix - lambda I)`, rejected unless it is orthogonal to all three rows (this
   guards against repeated eigenvalues).
6. **Choose the ellipse.** `M` is positive semi-definite, so the ellipse solution is
   the eigenvector of the largest eigenvalue; it must satisfy `4AC - B^2 > 0`.
7. **Convert to geometry.** The center solves the gradient equations
   `2A x + B y = -D`, `B x + 2C y = -E`. With `F0` the conic value at the center,
   the quadratic form has eigenvalues `mu = (A+C)/2 +/- sqrt(((A-C)/2)^2 + (B/2)^2)`
   and the semi-axes are `sqrt(-F0 / mu)`. The rotation angle is
   `0.5 * atan2(B, A - C)`, adjusted so it is the direction of the major axis.
   Everything is scaled back to grid units.
8. **Validate.** All values must be finite, the semi-axes positive, and the major
   axis no more than `MAX_RADIUS_TO_EXTENT` times the spread of the data.

The reported error is the rms Sampson distance, a first-order estimate of the
distance from each point to the ellipse.

## Drawing

The ellipse is drawn as a closed polygon of 120 segments, each point being
`center + R(angle) * (a cos t, b sin t)`. The supplied framework has no ellipse
helper, so this is done directly.

## Cases tested

| Case | Result |
|---|---|
| Horizontal, vertical and rotated ellipses | Recovered to about 1e-6 |
| Nearly circular ellipse and a true circle | Recovered; circle gives equal axes |
| Exactly 5 points | Recovered |
| Translation by (1000, -500) | Recovered |
| 0 to 4 points, duplicates | `TOO_FEW_POINTS` |
| Collinear points | `COLLINEAR` |
| Short arcs, non-elliptical (hyperbola) data | No crash; finite ellipse or `DEGENERATE` |
| Poorly distributed points | Same as above |

The fit was compared with an independent numpy implementation of the same method
on 500 noisy random ellipses; parameters agreed to about 1e-13. The 3 x 3 eigen
helpers were checked against numpy on 2,000 random matrices (errors near 1e-14).
numpy is a development-time check only.