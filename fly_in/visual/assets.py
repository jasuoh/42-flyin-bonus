"""Loading of fonts and images."""

from pathlib import Path

import pygame as pg

FOLDER = Path(__file__).parent / "assets"
SIZE = (1280, 720)
MIN_UI = 0.6


def ui_scale(size: tuple[int, int]) -> float:
    """Return how much bigger than the base size the window is.

    Args:
        size: Window size in pixels.

    Returns:
        1.0 at 1280x720, larger on bigger windows, never below MIN_UI.
    """
    return max(MIN_UI, min(size[0] / SIZE[0], size[1] / SIZE[1]))


class Assets:
    """All fonts and images used by the visual.

    Fonts follow the UI scale, sprites are scaled on demand and cached.
    """

    def __init__(self) -> None:
        """Load the source images and the fonts for UI scale 1."""
        self._font_file = str(FOLDER / "font.ttf")
        self._fonts: dict[int, pg.font.Font] = {}
        self._sprites: dict[tuple[str, int], pg.Surface] = {}
        self._zone = self._load("zone/zone.png")
        self._drone = [self._load(f"drone/drone_move_{index}.png")
                       for index in range(6)]
        self.layers = [self._load(f"background/{index}.png")
                       for index in range(1, 5)]
        self.icon = self._load("icon_128.png")
        self.ui = 0.0
        self.set_ui(1.0)

    def set_ui(self, ui: float) -> None:
        """Pick the fonts for a UI scale.

        Args:
            ui: Scale factor, see ui_scale.
        """
        if ui == self.ui:
            return
        self.ui = ui
        self.title = self._font(72)
        self.big = self._font(28)
        self.font = self._font(18)
        self.small = self._font(14)

    def _font(self, size: int) -> pg.font.Font:
        """Return the font at a base size times the UI scale.

        Args:
            size: Size at UI scale 1.

        Returns:
            The cached font.
        """
        pixels = max(8, round(size * self.ui))
        if pixels not in self._fonts:
            self._fonts[pixels] = pg.font.Font(self._font_file, pixels)
        return self._fonts[pixels]

    def _load(self, name: str) -> pg.Surface:
        """Load an image with transparency.

        Args:
            name: Path inside the assets folder.

        Returns:
            The image.
        """
        return pg.image.load(str(FOLDER / name)).convert_alpha()

    def _scaled(
        self, key: str, image: pg.Surface, size: int
    ) -> pg.Surface:
        """Scale an image to a square and cache it.

        Args:
            key: Cache name of the image.
            image: Source image.
            size: Width and height in pixels.

        Returns:
            The scaled image.
        """
        if (key, size) not in self._sprites:
            self._sprites[key, size] = pg.transform.smoothscale(
                image, (size, size))
        return self._sprites[key, size]

    def drone_frames(self, size: int) -> list[pg.Surface]:
        """Return the drone animation at a size.

        Args:
            size: Width and height in pixels.

        Returns:
            The six animation frames.
        """
        return [self._scaled(f"drone{index}", frame, size)
                for index, frame in enumerate(self._drone)]

    def zone_sprite(self, color: str | None, size: int) -> pg.Surface:
        """Return the zone sprite tinted in a map color.

        Args:
            color: Color name from the map, or None.
            size: Width and height in pixels.

        Returns:
            The tinted sprite, white for unknown colors. Cached per color
            and size.
        """
        name = color or "white"
        key = f"zone:{name}"
        if (key, size) not in self._sprites:
            try:
                tint = pg.Color(name)
            except ValueError:
                tint = pg.Color("white")
            sprite = self._scaled("zone", self._zone, size).copy()
            sprite.fill(tint, special_flags=pg.BLEND_RGBA_MULT)
            self._sprites[key, size] = sprite
        return self._sprites[key, size]
