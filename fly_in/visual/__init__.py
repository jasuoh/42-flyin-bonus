"""Pygame visualisation of a planned simulation."""

import os

os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")

from fly_in.visual.app import VisualApp  # noqa: E402

__all__ = ["VisualApp"]
