"""Loading of fonts and images."""

from pathlib import Path

import pygame as pg

FOLDER = Path(__file__).parent / "assets"
SIZE = (1280, 720)


class Assets:
    """All fonts and images used by the visual."""

    def __init__(self) -> None:
        """Load fonts, sprites and background layers."""
        font = str(FOLDER / "font.ttf")
        self.title = pg.font.Font(font, 72)
        self.big = pg.font.Font(font, 28)
        self.font = pg.font.Font(font, 18)
        self.small = pg.font.Font(font, 14)
        self.zone = self._image("zone/zone.png", 44)
        self.drone_frames = [
            self._image(f"drone/drone_move_{index}.png", 34)
            for index in range(6)
        ]
        self.layers = [
            pg.transform.scale(self._load(f"background/{index}.png"), SIZE)
            for index in range(1, 5)
        ]
        self.icon = self._load("icon_128.png")
        self._tinted: dict[str, pg.Surface] = {}

    def _load(self, name: str) -> pg.Surface:
        """Load an image with transparency.

        Args:
            name: Path inside the assets folder.

        Returns:
            The image.
        """
        return pg.image.load(str(FOLDER / name)).convert_alpha()

    def _image(self, name: str, size: int) -> pg.Surface:
        """Load an image and scale it to a square.

        Args:
            name: Path inside the assets folder.
            size: Width and height in pixels.

        Returns:
            The scaled image.
        """
        return pg.transform.smoothscale(self._load(name), (size, size))

    def zone_sprite(self, color: str | None) -> pg.Surface:
        """Return the zone sprite tinted in a map color.

        Args:
            color: Color name from the map, or None.

        Returns:
            The tinted sprite, white for unknown colors. Cached per color.
        """
        name = color or "white"
        if name not in self._tinted:
            try:
                tint = pg.Color(name)
            except ValueError:
                tint = pg.Color("white")
            sprite = self.zone.copy()
            sprite.fill(tint, special_flags=pg.BLEND_RGBA_MULT)
            self._tinted[name] = sprite
        return self._tinted[name]
