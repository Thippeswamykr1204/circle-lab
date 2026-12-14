# Testing Report

Environment: macOS (Apple silicon), Python 3.15 from python.org (bundled Tk 8.6 or
newer), standard library only.

## Summary of required checks

| Test | Expected result | Actual result | Status |
|---|---|---|---|
| Application startup | Grid appears | 20 x 20 gray points, centered in the window (`Initial_Grid.png`) | Pass |
| Circle drag | Preview updates | Dashed blue preview circle follows the mouse while the button is held | Pass |
| Circle rasterization | Points highlighted | Points nearest the circle turn blue as a connected ring; thick blue original circle and thin red inner and outer circles drawn (`Circle_Rasterization.png`) | Pass |
| Problem 1 reset | Grid returns to gray | A new press clears the previous blue points and all three circles | Pass |
| Point selection | Color toggles | Click turns a point blue; clicking it again returns it to gray (`Selected_Points.png`) | Pass |
| Best-fit circle | Circle displayed | Red circle drawn for the selected points; status bar shows center, radius and rms error (`Best_Fit_Circle.png`) | Pass |
| Clear command | Grid resets | C turns every point gray and removes the fitted shape | Pass |
| Invalid input | No crash | Status-bar message shown for each invalid selection; no crash | Pass |

## Automated tests

Run from the repository root:

    python3 -m unittest discover -s tests -t . -v

Result: **88 tests, all passing.**

| Module | Tests | What they check |
|---|---|---|
| `test_grid.py` | 7 | Grid/canvas round trip, centering, uniform spacing, 400 points, nearest-point pick and rejection of far clicks |
| `test_rasterizer.py` | 13 | Degenerate and non-finite input, exact lattice points, radial error at most 0.5, inner/outer = min/max, mirror symmetry, no gaps, no interior points, circles partly or wholly outside the grid, tiny circle |
| `test_session.py` | 8 | Exact center without snapping, drag updates radius, release rasterizes, click without drag, reset on new press, resize keeps the circle |
| `test_linalg.py` | 11 | Gaussian elimination (row swap, small pivot, singular and zero matrices), 3x3 eigenvalues including a complex pair, null vectors, repeated eigenvalue |
| `test_fitting.py` | 15 | Exact circles, translation invariance, noisy and partial-arc data, 0/1/2 points, duplicates, collinear, nearly collinear, NaN input, determinism |
| `test_selection_session.py` | 10 | Toggle, far clicks ignored, valid and invalid fits, stale fit discarded, clear, repeated fits |
| `test_ellipse.py` | 24 | Horizontal, vertical, rotated, nearly circular and circular data, exactly 5 points, 200 random exact ellipses, noisy data, partial arcs, non-elliptical data, too few points, duplicates, collinear, NaN, outline geometry, selection session with the ellipse fit |

Cross-checks (development time only; numpy and scipy are not used by the program):

- Circle fit: agreed with scipy's least-squares optimizer to about 1e-16 (rms error)
  on 300 random noisy fits.
- Ellipse fit: agreed with an independent numpy implementation of the same method to
  about 1e-13 on 500 noisy fits, and recovered 3000 random exact ellipses with a
  worst parameter error of 5e-7.
- 3x3 eigenvalue helpers: agreed with numpy to about 1e-14 on 2000 random matrices.

## Manual tests (GUI)

### Problem 1 - `python3 -m circlelab.problem1_app`

| Test | Expected result | Actual result | Status |
|---|---|---|---|
| Startup | 20 x 20 gray points, 400 in total | 400 gray points shown | Pass |
| Circle drag | Dashed preview circle follows the mouse | Preview radius updates continuously | Pass |
| Circle rasterization | Nearest points turn blue; thick blue original circle; thin red inner and outer circles | As expected; ring of blue points has no gaps | Pass |
| Center not snapped | Circle is centered exactly where the button was pressed | Center follows the exact press position, not the nearest grid point | Pass |
| Reset | A new press clears the previous points and circles | Previous result removed; all points gray | Pass |
| Click without drag | Nothing is drawn, no error | Grid stays all gray | Pass |
| Small and large circles | Works, including circles running past the grid edge | Points outside the grid are skipped; no crash | Pass |
| Window resize | Grid and circle scale together | Stay aligned after resizing | Pass |

### Problem 2 - `python3 -m circlelab.problem2_app`

| Test | Expected result | Actual result | Status |
|---|---|---|---|
| Startup | All points gray | 400 gray points | Pass |
| Select / deselect | Click toggles gray and blue | Toggles each time; status bar shows the count | Pass |
| G with valid points | Best-fit circle drawn, status bar shows center, radius, rms error | For the 8 points in the screenshot: center (9.30, 9.00), radius 5.13, rms error 0.268 | Pass |
| G with 0, 1, 2 points | Message asking for at least 3 points, no crash | "Select at least 3 distinct points to fit a circle." | Pass |
| G with collinear points | Rejected with a message, no circle | "The selected points lie on a straight line; no circle fits them." | Pass |
| Selection changed after G | Stale circle removed until G is pressed again | Red circle disappears when a point is toggled | Pass |
| C | Selection and circle cleared | All points gray, no circle | Pass |
| Repeated fit / clear cycles | Works every time | Same result on every cycle | Pass |

### Extra credit - `python3 -m circlelab.ellipse_app`

| Test | Expected result | Actual result | Status |
|---|---|---|---|
| 5 points on an ellipse, press G | Red ellipse passes through all 5 points, rms error 0.000 | Outline passes through all 5 points; rms error 0.000 | Pass |
| 4 points, press G | Message asking for at least 5 points, no crash | "Select at least 5 distinct points to fit an ellipse." | Pass |
| Collinear points, press G | Rejected with a message, no ellipse | "The selected points lie on a straight line; no ellipse fits them." | Pass |
| 8 or more points around a rough oval | Ellipse drawn close to all points, small rms error | For 7 points in the screenshot: center (6.92, 8.43), semi-axes 3.25 and 2.38, angle 41.1 degrees, rms error 0.248 | Pass |
| Horizontal / vertical / tilted ellipse | Axes and tilt match the points | Orientation follows the points | Pass |
| Nearly circular points | Ellipse with almost equal axes | Axes nearly equal | Pass |
| Change selection after G | Stale ellipse removed until G is pressed again | Ellipse disappears when a point is toggled | Pass |
| C | Selection and ellipse cleared | All points gray, no ellipse | Pass |

## Screenshots

Stored in `docs/screenshots/`:

- `Initial_Grid.png` - startup state of the programs
- `Circle_Rasterization.png` - Problem 1 completed result
- `Selected_Points.png` - Problem 2 selection state (8 points)
- `Best_Fit_Circle.png` - Problem 2 final output for the same 8 points
- `Best_Fit_Ellipse.png` - extra credit result

## Known limitations

- Problem 1: a circle that encloses the whole grid, lies outside it, or is smaller
  than the spacing and centered between points selects no points.
- The ellipse fit is algebraic; on noisy partial arcs it can differ from the true
  geometric best fit.