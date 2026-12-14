"""Central configuration: every tunable constant lives here."""

# Grid layout
GRID_SIZE = 20            # points per row and per column
WINDOW_SIZE = 640         # initial window width and height in pixels
MARGIN_PX = 50            # space kept free around the grid

# Interaction
MIN_RADIUS_PX = 2.0       # drags shorter than this do not create a circle

# Colors
BACKGROUND = "#ffffff"
GRAY = "#7f7f7f"
BLUE = "#1f4fd8"
RED = "#d62828"

# Drawing sizes in pixels
GRID_POINT_RADIUS_PX = 3
SELECTED_POINT_RADIUS_PX = 5
ORIGINAL_CIRCLE_WIDTH = 4
BOUND_CIRCLE_WIDTH = 1
PREVIEW_CIRCLE_WIDTH = 1
PREVIEW_DASH = (4, 3)

# Problem 2: selection and fitting
PICK_RADIUS_PX = 12               # a click selects a point only within this distance
FIT_CIRCLE_WIDTH = 2
MIN_FIT_POINTS = 3                # distinct points needed to define a circle
COLLINEARITY_TOLERANCE = 1e-9     # normalized scatter determinant below this = collinear
MAX_RADIUS_TO_EXTENT = 1e6        # radius far beyond the data spread = unstable fit
SINGULAR_TOLERANCE = 1e-12        # relative pivot size below this = singular system
MAX_REFINE_ITERATIONS = 25

# Extra credit: ellipse
MIN_ELLIPSE_POINTS = 5            # distinct points needed to define an ellipse
ELLIPSE_SEGMENTS = 120            # line segments used to draw an ellipse
ELLIPSE_VALIDITY_TOLERANCE = 1e-12   # 4ac - b^2 must exceed this for an ellipse