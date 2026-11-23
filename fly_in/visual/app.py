"""Window and main loop of the visualisation."""

import pygame as pg

from fly_in.models import DroneMap
from fly_in.routing import Move
from fly_in.visual.assets import MIN_UI, SIZE, Assets
from fly_in.visual.backdrop import Backdrop
from fly_in.visual.scenes import IntroScene, Scene, SimulationScene


class VisualApp:
    """Opens the window and runs the scenes."""

    FPS = 60
    SCREEN_SHARE = 0.85
    FULLSCREEN_KEYS = (pg.K_f, pg.K_F11)

    def __init__(self) -> None:
        """Start in fullscreen mode."""
        self.fullscreen = True

    def run(self, drone_map: DroneMap, moves: list[Move], title: str) -> None:
        """Show the simulation until the user quits.

        Args:
            drone_map: The parsed map.
            moves: The planned moves.
            title: Name shown in the side panel.
        """
        pg.init()
        try:
            pg.display.set_caption("Fly-In")
            self._apply_mode()
            assets = Assets()
            pg.display.set_icon(assets.icon)
            simulation = SimulationScene(assets, Backdrop(assets), drone_map,
                                         moves, title)
            self._loop(IntroScene(simulation))
        finally:
            pg.quit()

    def _apply_mode(self) -> None:
        """Open the display in fullscreen or as a resizable window.

        Fullscreen uses the native resolution of the monitor, the scenes
        lay themselves out again when they see the new size.
        """
        if self.fullscreen:
            desktop = pg.display.get_desktop_sizes()[0]
            pg.display.set_mode(desktop, pg.FULLSCREEN)
        else:
            pg.display.set_mode(self._window_size(), pg.RESIZABLE)

    def _window_size(self) -> tuple[int, int]:
        """Pick a 16:9 window that fills most of the screen.

        Returns:
            Window size in pixels, at least 1280x720 scaled by MIN_UI.
        """
        desktop = pg.display.get_desktop_sizes()[0]
        ui = max(MIN_UI, min(desktop[0] * self.SCREEN_SHARE / SIZE[0],
                             desktop[1] * self.SCREEN_SHARE / SIZE[1]))
        return round(SIZE[0] * ui), round(SIZE[1] * ui)

    def _loop(self, scene: Scene) -> None:
        """Run the frame loop and switch scenes.

        The window surface is fetched every frame, because it changes
        when the user resizes the window.

        Args:
            scene: First scene to show.
        """
        clock = pg.time.Clock()
        while not scene.quit:
            dt = clock.tick(self.FPS) / 1000
            for event in pg.event.get():
                if event.type == pg.QUIT:
                    return
                if (event.type == pg.KEYDOWN
                        and event.key in self.FULLSCREEN_KEYS):
                    self.fullscreen = not self.fullscreen
                    self._apply_mode()
                    continue
                scene.handle(event)
            scene.update(dt)
            screen = pg.display.get_surface()
            if screen is None:
                return
            scene.draw(screen)
            pg.display.flip()
            if scene.next is not None:
                scene = scene.next
