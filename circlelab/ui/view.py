"""Thin tkinter drawing layer. It knows pixels and colors, nothing about geometry."""

import tkinter as tk
from typing import Optional, Sequence, Tuple

from ..geometry import Point2D


class CanvasView:
    """Draws points and circles on a tkinter Canvas, grouped by tag for cheap redraws."""

    def __init__(self, canvas: tk.Canvas) -> None:
        self._canvas = canvas

    def clear(self, tag: str) -> None:
        self._canvas.delete(tag)

    def draw_point(self, center: Point2D, radius_px: float, color: str, tag: str) -> None:
        self._canvas.create_oval(center.x - radius_px, center.y - radius_px,
                                 center.x + radius_px, center.y + radius_px,
                                 fill=color, outline=color, tags=tag)

    def draw_circle(self, center: Point2D, radius_px: float, color: str, width: int,
                    tag: str, dash: Optional[Tuple[int, int]] = None) -> None:
        options = {"outline": color, "width": width, "tags": tag}
        if dash:
            options["dash"] = dash
        self._canvas.create_oval(center.x - radius_px, center.y - radius_px,
                                 center.x + radius_px, center.y + radius_px,
                                 **options)

    def draw_polygon(self, vertices: Sequence[Point2D], color: str, width: int,
                     tag: str) -> None:
        """Draw a closed, unfilled outline through ``vertices``."""
        flat = [coordinate for vertex in vertices for coordinate in (vertex.x, vertex.y)]
        self._canvas.create_polygon(flat, outline=color, fill="", width=width, tags=tag)