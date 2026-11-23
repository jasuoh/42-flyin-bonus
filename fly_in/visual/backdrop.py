"""Animated background behind every scene."""

import random

import pygame as pg

from fly_in.visual.assets import SIZE, Assets


class Backdrop:
    """Parallax sky layers with falling flakes.

    Positions are stored as fractions of the window, so the backdrop
    follows any window size.
    """

    SPEEDS = (4.0, 8.0, 14.0, 24.0)
    FLAKES = 40

    def __init__(self, assets: Assets) -> None:
        """Set up the layers and the flakes.

        Args:
            assets: Loaded assets.
        """
        self._sources = assets.layers
        self._layers: list[pg.Surface] = []
        self._size = (0, 0)
        self._scroll = [0.0 for _ in self._sources]
        self._flakes = [self._new_flake(random.random())
                        for _ in range(self.FLAKES)]

    def _new_flake(self, y: float) -> list[float]:
        """Create a flake at a random x position.

        Args:
            y: Start height as a fraction of the window.

        Returns:
            [x, y, speed, radius], x, y and speed relative to the window.
        """
        return [random.random(), y,
                random.uniform(15, 60) / SIZE[1], random.uniform(1, 3)]

    def update(self, dt: float) -> None:
        """Scroll the layers and move the flakes.

        Args:
            dt: Seconds since the last frame.
        """
        for index, speed in enumerate(self.SPEEDS):
            self._scroll[index] = (self._scroll[index]
                                   + speed * dt / SIZE[0]) % 1.0
        for flake in self._flakes:
            flake[1] += flake[2] * dt
            if flake[1] > 1.0:
                flake[:] = self._new_flake(0.0)

    def _fit(self, size: tuple[int, int]) -> None:
        """Scale the layers so they cover the window.

        Args:
            size: Window size in pixels.
        """
        self._size = size
        self._layers = []
        for layer in self._sources:
            factor = max(size[0] / layer.get_width(),
                         size[1] / layer.get_height())
            self._layers.append(pg.transform.scale(layer, (
                round(layer.get_width() * factor),
                round(layer.get_height() * factor))))

    def draw(self, surface: pg.Surface) -> None:
        """Draw the background.

        Args:
            surface: Target surface.
        """
        width, height = surface.get_size()
        if (width, height) != self._size:
            self._fit((width, height))
        for layer, scroll in zip(self._layers, self._scroll):
            left = scroll * layer.get_width()
            top = height - layer.get_height()
            surface.blit(layer, (left, top))
            surface.blit(layer, (left - layer.get_width(), top))
        ui = height / SIZE[1]
        for x, y, _, radius in self._flakes:
            pg.draw.circle(surface, "white", (x * width, y * height),
                           radius * ui)
