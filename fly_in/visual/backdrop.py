import random

import pygame as pg

from fly_in.visual.assets import SIZE, Assets


class Backdrop:
    SPEEDS = (4.0, 8.0, 14.0, 24.0)
    FLAKES = 40

    def __init__(self, assets: Assets) -> None:
        self._layers = assets.layers
        self._scroll = [0.0 for _ in self._layers]
        self._flakes = [self._new_flake(random.uniform(0, SIZE[1]))
                        for _ in range(self.FLAKES)]

    def _new_flake(self, y: float) -> list[float]:
        return [random.uniform(0, SIZE[0]), y,
                random.uniform(15, 60), random.uniform(1, 3)]

    def update(self, dt: float) -> None:
        for index, speed in enumerate(self.SPEEDS):
            self._scroll[index] = (self._scroll[index] + speed * dt) % SIZE[0]
        for flake in self._flakes:
            flake[1] += flake[2] * dt
            if flake[1] > SIZE[1]:
                flake[:] = self._new_flake(0)

    def draw(self, surface: pg.Surface) -> None:
        for layer, scroll in zip(self._layers, self._scroll):
            surface.blit(layer, (scroll, 0))
            surface.blit(layer, (scroll - SIZE[0], 0))
        for x, y, _, radius in self._flakes:
            pg.draw.circle(surface, "white", (x, y), radius)
