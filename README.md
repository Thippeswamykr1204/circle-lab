# Circle Lab

Candidate: Thippeswamy

A 20 x 20 grid of points with three programs:

- **Problem 1** - draw a circle with the mouse; the program highlights the grid
  points that best represent it and draws the original, inner and outer circles.
- **Problem 2** - select grid points with the mouse; the program fits and draws the
  best-fit circle through them.
- **Extra credit** - the same selection interface, fitting a best-fit ellipse.

Implemented in Python 3 using only the standard library (`tkinter`, `math`,
`unittest`). No third-party packages are required.

## Development environment

- macOS (Apple silicon)
- Editor: Visual Studio Code. There is no Visual Studio solution or project file
  because this is a Python project; nothing needs to be configured or built.
- Python 3.15 from python.org (bundled Tk 8.6 or newer). The logic and the unit
  tests also run on Python 3.12.

## Requirements

- Python 3.10 or newer with tkinter.
- macOS: use the installer from python.org, which bundles a modern Tk. With
  Homebrew Python run `brew install python-tk@<your Python version>`.
- If the window opens completely black on macOS, Python is using Apple's old
  built-in Tk 8.5 (the terminal prints a Tk deprecation warning). Run the app with
  the python.org Python instead, for example
  `/Library/Frameworks/Python.framework/Versions/<version>/bin/python3 -m circlelab.problem1_app`.

## Build and run

There is nothing to build. From the repository root (the folder containing
`circlelab/`):

    python3 -m circlelab.problem1_app
    python3 -m circlelab.problem2_app
    python3 -m circlelab.ellipse_app

## Problem 1 controls

| Action | Result |
|---|---|
| Press left button | Sets the circle center at the exact mouse position and clears the previous result |
| Drag with left button | Dashed preview circle follows the mouse |
| Release left button | Preview is removed; points are highlighted and the three circles are drawn |
| Esc | Quit |

Resulting display: selected points blue, other points gray, original circle thick
blue, inner and outer circles thin red.

## Problem 2 and extra credit controls

Both programs use the same controls.

| Action | Result |
|---|---|
| Click a grid point | Toggles it between gray (unselected) and blue (selected); clicks far from any point are ignored |
| G | Fits and draws the best-fit shape in red; the status bar shows its parameters and rms error, or why the fit was rejected |
| C | Deselects everything and removes the fitted shape |
| Esc | Quit |

Problem 2 needs at least 3 distinct points and draws a circle. The extra credit
needs at least 5 distinct points and draws an ellipse. Changing the selection after
a fit removes the fitted shape, since it no longer matches the selected points;
press G again to refit.

## Algorithms

Full derivations and edge cases are in `docs/ALGORITHMS.md`.

- **Problem 1 (circle rasterization).** Mouse positions are converted from pixels to
  grid units and the radius is the Euclidean distance from the press point, kept as a
  float. The circle center is never snapped. For every grid row and every grid column
  the program computes where the circle crosses it and selects the nearest grid
  point; the union of both passes gives a connected ring in O(N) for an N x N grid.
  Every selected point is within half a grid spacing of the circle. The inner and
  outer circles use the minimum and maximum distance from the original center to the
  selected points.
- **Problem 2 (best-fit circle).** The data is shifted to its centroid, then the
  algebraic least-squares circle `x^2 + y^2 + Ax + By + C = 0` is found from a 3 x 3
  normal-equation system solved by Gaussian elimination with partial pivoting. The
  center is `(-A/2, -B/2)` and the radius is `sqrt((A^2 + B^2)/4 - C)`. A few
  Gauss-Newton steps then minimize the true geometric distance. Fewer than 3 distinct
  points, collinear points, non-finite values and non-positive radius squared are
  rejected.
- **Extra credit (best-fit ellipse).** Direct least squares (Halir and Flusser) with
  the constraint `4AC - B^2 > 0`, reduced to a 3 x 3 eigenproblem solved without
  libraries. The conic coefficients are converted to center, semi-axes and rotation
  angle, and the ellipse is drawn as a 120-segment closed polygon.

## Mapping to the recommended architecture

| Recommended module | Where it is in this project |
|---|---|
| `MyCanvas` (input, state, rendering) | `problem1_app.py`, `problem2_app.py`, `ellipse_app.py` (events and rendering) with `session.py` and `selection_session.py` (state) |
| `GridModel` | `grid.py` (`GridPoint`, `CoordinateMapper.all_points`); selection state lives in the sessions |
| `CoordinateMapper` | `grid.py` (`CoordinateMapper`) |
| `GeometryUtils` | `geometry.py`, `linalg.py` |
| `CircleRasterizer` | `rasterizer.py` |
| `CircleFitter` | `fitting.py` |
| `EllipseFitter` | `ellipse.py` |
| Canvas framework (GLUT / OpenGL) | tkinter `Canvas`, wrapped by `ui/view.py` |

## Tests

    python3 -m unittest discover -s tests -t . -v

88 tests cover every module except the tkinter layer. Results and manual GUI tests
are recorded in `docs/TESTING.md`.

## Layout

    circlelab/
      config.py             all constants (grid size, colors, widths, tolerances)
      geometry.py           Point2D, Circle, Ellipse, distance
      grid.py               CoordinateMapper (grid space <-> pixels), GridPoint
      rasterizer.py         rasterize_circle(): the Problem 1 algorithm
      session.py            Problem 1 press / drag / release state machine
      linalg.py             Gaussian elimination, 3x3 eigenvalue helpers
      fitting.py            fit_circle(): the Problem 2 algorithm and validation
      ellipse.py            fit_ellipse(): the extra credit algorithm, outline
      selection_session.py  selection and fit state shared by Problems 2 and extra credit
      ui/view.py            thin tkinter drawing helpers
      problem1_app.py       Problem 1 event wiring and rendering
      problem2_app.py       Problem 2 event wiring and rendering
      ellipse_app.py        extra credit event wiring and rendering
    tests/                  unit tests for every module except the GUI layer
    docs/ALGORITHMS.md      how each problem is solved and how edge cases are handled
    docs/TESTING.md         automated and manual test results
    docs/screenshots/       screenshots of each program

The geometry modules never import tkinter, so all algorithms are testable without
a display. The GUI modules only translate events into model calls and redraw.

## Known limitations

- Problem 1: a circle that encloses the whole grid, lies entirely outside it, or is
  smaller than the spacing and centered between points selects no points. In those
  cases only the original circle is drawn.
- Problem 1: the inner and outer circles are the minimum and maximum distance of the
  selected points. They usually, but not always, bracket the original radius.
- Problem 2 and extra credit: fewer than the required number of distinct points,
  collinear points and numerically unstable selections are rejected with a message
  in the status bar.
- The extra credit fit is algebraic (direct least squares). On noisy data from a
  short arc it can differ from the true geometric best fit.