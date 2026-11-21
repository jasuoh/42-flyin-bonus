"""Intro and simulation scenes of the visual."""

from abc import ABC, abstractmethod

import pygame as pg

from fly_in.models import DroneMap, ZoneType
from fly_in.routing import Move
from fly_in.visual.assets import SIZE, Assets
from fly_in.visual.backdrop import Backdrop
from fly_in.visual.layout import MapLayout
from fly_in.visual.replay import Replay

ACCENT = "mediumpurple1"
PANEL = pg.Rect(990, 70, 270, 600)


class Scene(ABC):
    """Base class of a screen with its own input and drawing."""

    def __init__(self, assets: Assets, backdrop: Backdrop) -> None:
        """Store the shared assets and backdrop.

        Args:
            assets: Loaded assets.
            backdrop: Animated background.
        """
        self.assets = assets
        self.backdrop = backdrop
        self.next: Scene | None = None
        self.quit = False

    @abstractmethod
    def handle(self, event: pg.event.Event) -> None:
        """React to one input event.

        Args:
            event: The pygame event.
        """

    def update(self, dt: float) -> None:
        """Advance the animation.

        Args:
            dt: Seconds since the last frame.
        """
        self.backdrop.update(dt)

    def draw(self, surface: pg.Surface) -> None:
        """Draw the scene.

        Args:
            surface: Target surface.
        """
        self.backdrop.draw(surface)

    def text(
        self, surface: pg.Surface, font: pg.font.Font, text: str,
        anchor: str, pos: tuple[float, float], color: str = "white"
    ) -> pg.Rect:
        """Draw text with a colored shadow.

        Args:
            surface: Target surface.
            font: Font to use.
            text: Text to draw.
            anchor: Rect attribute to place, e.g. 'center' or 'topleft'.
            pos: Position of the anchor.
            color: Text color.

        Returns:
            The rectangle of the drawn text.
        """
        shadow = font.render(text, True, ACCENT)
        label = font.render(text, True, color)
        rect = label.get_rect(**{anchor: pos})
        surface.blit(shadow, rect.move(2, 2))
        surface.blit(label, rect)
        return rect


class IntroScene(Scene):
    """Title screen shown before the simulation."""

    def __init__(self, following: Scene) -> None:
        """Create the intro.

        Args:
            following: Scene to show after a key press or click.
        """
        super().__init__(following.assets, following.backdrop)
        self.following = following

    def handle(self, event: pg.event.Event) -> None:
        """Start on any key or click, quit on Escape.

        Args:
            event: The pygame event.
        """
        if event.type == pg.KEYDOWN and event.key == pg.K_ESCAPE:
            self.quit = True
        elif event.type in (pg.KEYDOWN, pg.MOUSEBUTTONDOWN):
            self.next = self.following

    def draw(self, surface: pg.Surface) -> None:
        """Draw the title screen.

        Args:
            surface: Target surface.
        """
        super().draw(surface)
        center = SIZE[0] / 2
        self.text(surface, self.assets.title, "Fly-In", "center",
                  (center, SIZE[1] / 3))
        self.text(surface, self.assets.font, "by jawosylu", "topleft",
                  (10, 6))
        self.text(surface, self.assets.font,
                  "Press a key or click to start", "center",
                  (center, SIZE[1] - 90))


class SimulationScene(Scene):
    """Replay of the planned simulation with controls."""

    SPEEDS = (0.4, 0.7, 1.2, 2.0, 4.0)
    STEP_SPEED = 3.0
    LABEL_LIMIT = 60

    def __init__(
        self, assets: Assets, backdrop: Backdrop, drone_map: DroneMap,
        moves: list[Move], title: str
    ) -> None:
        """Prepare the layout, the replay and the static network.

        Args:
            assets: Loaded assets.
            backdrop: Animated background.
            drone_map: The parsed map.
            moves: The planned moves.
            title: Name shown in the side panel.
        """
        super().__init__(assets, backdrop)
        self.map = drone_map
        self.title = title
        layout = MapLayout(drone_map, pg.Rect(90, 90, 840, 530))
        self.replay = Replay(drone_map, moves, layout)
        self.layout = layout
        self.time = 0.0
        self.target: float | None = None
        self.paused = False
        self.speed = 1
        self._frame = 0.0
        self._network = self._draw_network()

    def handle(self, event: pg.event.Event) -> None:
        """Handle the playback keys.

        Args:
            event: The pygame event.
        """
        if event.type != pg.KEYDOWN:
            return
        if event.key == pg.K_ESCAPE:
            self.quit = True
        elif event.key == pg.K_SPACE:
            self.paused = not self.paused
        elif event.key == pg.K_RIGHT:
            self._step(1)
        elif event.key == pg.K_LEFT:
            self._step(-1)
        elif event.key == pg.K_UP:
            self.speed = min(self.speed + 1, len(self.SPEEDS) - 1)
        elif event.key == pg.K_DOWN:
            self.speed = max(self.speed - 1, 0)
        elif event.key == pg.K_r:
            self.time, self.target, self.paused = 0.0, None, False

    def _step(self, direction: int) -> None:
        """Pause and step one turn back or forward.

        Repeated presses add up, because the step starts from the pending
        target turn.

        Args:
            direction: -1 for back, 1 for forward.
        """
        self.paused = True
        if self.target is not None:
            turn = int(self.target) + direction
        elif direction > 0:
            turn = int(self.time) + 1
        else:
            turn = Replay.shown_turn(self.time) - 1
        self.target = float(min(max(turn, 0), self.replay.turns))

    def update(self, dt: float) -> None:
        """Advance the time towards the target or play on.

        Args:
            dt: Seconds since the last frame.
        """
        super().update(dt)
        self._frame += dt * 12
        step = dt * self.SPEEDS[self.speed]
        if self.target is not None:
            step = dt * max(self.SPEEDS[self.speed], self.STEP_SPEED)
            if abs(self.target - self.time) <= step:
                self.time, self.target = self.target, None
            else:
                self.time += step if self.target > self.time else -step
        elif not self.paused:
            self.time = min(self.time + step, float(self.replay.turns))

    def _draw_network(self) -> pg.Surface:
        """Draw zones and connections once.

        Returns:
            A transparent surface with the static network.
        """
        surface = pg.Surface(SIZE, pg.SRCALPHA)
        for link in self.map.connections:
            width = 2 + min(link.max_link_capacity, 4)
            pg.draw.line(surface, "white", self.layout.point(link.zone_a),
                         self.layout.point(link.zone_b), width)
        for zone in self.map.zones.values():
            point = self.layout.point(zone.name)
            sprite = self.assets.zone_sprite(zone.color)
            surface.blit(sprite, sprite.get_rect(center=point))
            if zone.zone_type.is_blocked:
                for corner in ((-14, -14, 14, 14), (-14, 14, 14, -14)):
                    pg.draw.line(surface, "red3", point + corner[:2],
                                 point + corner[2:], 4)
            self.text(surface, self.assets.small, zone.name, "midtop",
                      (point.x, point.y + 24))
            if zone.zone_type is not ZoneType.NORMAL:
                self.text(surface, self.assets.small, zone.zone_type.value,
                          "midbottom", (point.x, point.y - 24), "gold")
        return surface

    def draw(self, surface: pg.Surface) -> None:
        """Draw the map, the drones and the panel.

        Args:
            surface: Target surface.
        """
        super().draw(surface)
        surface.blit(self._network, (0, 0))
        turn = Replay.shown_turn(self.time)
        self._draw_capacities(surface, turn)
        self._draw_drones(surface)
        self._draw_panel(surface, turn)

    def _draw_capacities(self, surface: pg.Surface, turn: int) -> None:
        """Draw the occupancy label of every zone.

        Args:
            surface: Target surface.
            turn: Turn shown.
        """
        occupancy = self.replay.occupancy(turn)
        for zone in self.map.zones.values():
            point = self.layout.point(zone.name)
            used = occupancy.get(zone.name, 0)
            if zone.name == self.map.end.name:
                label = f"{used} delivered"
            elif zone.is_unlimited:
                label = f"{used} waiting"
            else:
                label = f"{used}/{zone.max_drones}"
            self.text(surface, self.assets.small, label, "midtop",
                      (point.x, point.y + 42), "lightcyan")

    def _draw_drones(self, surface: pg.Surface) -> None:
        """Draw every visible drone at its animated position.

        Args:
            surface: Target surface.
        """
        sprite = self.assets.drone_frames[int(self._frame) % 6]
        labels = self.map.nb_drones <= self.LABEL_LIMIT
        for drone in self.replay.drones:
            if self.replay.is_hidden(drone, self.time):
                continue
            point = self.replay.position(drone, self.time)
            surface.blit(sprite, sprite.get_rect(center=point))
            if labels:
                self.text(surface, self.assets.small, f"D{drone}",
                          "midtop", (point.x, point.y + 12))

    def _draw_panel(self, surface: pg.Surface, turn: int) -> None:
        """Draw the side panel and the key help.

        Args:
            surface: Target surface.
            turn: Turn shown.
        """
        box = pg.Surface(PANEL.size, pg.SRCALPHA)
        box.fill((40, 30, 70, 140))
        surface.blit(box, PANEL)
        pg.draw.rect(surface, "white", PANEL, 2, 6)
        x, y = PANEL.left + 16, PANEL.top + 12
        state = "paused" if self.paused else (
            f"{self.SPEEDS[self.speed]} turns/s")
        lines = [
            (self.assets.big, self.title),
            (self.assets.font, f"Turn {turn} / {self.replay.turns}"),
            (self.assets.font, f"Drones {self.map.nb_drones}   {state}"),
        ]
        tokens = self.replay.tokens.get(turn, [])
        lines += [(self.assets.small, token) for token in tokens[:16]]
        if len(tokens) > 16:
            lines.append((self.assets.small, f"+{len(tokens) - 16} more"))
        for font, line in lines:
            y = self.text(surface, font, line, "topleft", (x, y)).bottom + 6
        self.text(surface, self.assets.small,
                  "Space pause   Left/Right step   Up/Down speed   "
                  "R restart   Esc quit", "bottomleft", (20, SIZE[1] - 12))
