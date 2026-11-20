import pygame as pg

from fly_in.models import DroneMap
from fly_in.routing import Move
from fly_in.visual.assets import SIZE, Assets
from fly_in.visual.backdrop import Backdrop
from fly_in.visual.scenes import IntroScene, Scene, SimulationScene


class VisualApp:
    FPS = 60

    def run(self, drone_map: DroneMap, moves: list[Move], title: str) -> None:
        pg.init()
        try:
            screen = pg.display.set_mode(SIZE, pg.SCALED | pg.RESIZABLE)
            pg.display.set_caption("Fly-In")
            assets = Assets()
            pg.display.set_icon(assets.icon)
            simulation = SimulationScene(assets, Backdrop(assets), drone_map,
                                         moves, title)
            self._loop(screen, IntroScene(simulation))
        finally:
            pg.quit()

    def _loop(self, screen: pg.Surface, scene: Scene) -> None:
        clock = pg.time.Clock()
        while not scene.quit:
            dt = clock.tick(self.FPS) / 1000
            for event in pg.event.get():
                if event.type == pg.QUIT:
                    return
                scene.handle(event)
            scene.update(dt)
            scene.draw(screen)
            pg.display.flip()
            if scene.next is not None:
                scene = scene.next
