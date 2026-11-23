"""Intro and simulation scenes of the visual."""

from abc import ABC, abstractmethod
from collections.abc import Mapping
from typing import TypeVar

import pygame as pg
from pygame import Vector2

from fly_in.models import DroneMap, Zone, ZoneRole, ZoneType
from fly_in.routing import Move
from fly_in.visual.assets import SIZE, Assets, ui_scale
from fly_in.visual.backdrop import Backdrop
from fly_in.visual.inspector import AHEAD, Inspector, Selection
from fly_in.visual.layout import MapLayout
from fly_in.visual.replay import Replay

ACCENT = "mediumpurple1"
PANEL_FILL = (40, 30, 70, 140)
TIP_FILL = (40, 30, 70, 220)

Key = TypeVar("Key")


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
        """Pick the UI scale for the window and draw the background.

        Args:
            surface: Target surface.
        """
        self.assets.set_ui(ui_scale(surface.get_size()))
        self.backdrop.draw(surface)

    def px(self, value: float) -> int:
        """Convert a size at UI scale 1 to pixels.

        Args:
            value: Size in pixels of a 1280x720 window.

        Returns:
            The size for the current window.
        """
        return round(value * self.assets.ui)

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
        offset = max(1, self.px(2))
        surface.blit(shadow, rect.move(offset, offset))
        surface.blit(label, rect)
        return rect

    def box(
        self, surface: pg.Surface, rect: pg.Rect,
        fill: tuple[int, int, int, int]
    ) -> None:
        """Draw a translucent box with a white frame.

        Args:
            surface: Target surface.
            rect: Box area.
            fill: RGBA fill color.
        """
        inside = pg.Surface(rect.size, pg.SRCALPHA)
        inside.fill(fill)
        surface.blit(inside, rect)
        pg.draw.rect(surface, "white", rect, max(1, self.px(2)), self.px(6))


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
        width, height = surface.get_size()
        self.text(surface, self.assets.title, "Fly-In", "center",
                  (width / 2, height / 3))
        self.text(surface, self.assets.font, "by jawosylu", "topleft",
                  (self.px(10), self.px(6)))
        self.text(surface, self.assets.font,
                  "Press a key or click to start   F toggles fullscreen",
                  "center",
                  (width / 2, height - self.px(90)))


class SimulationScene(Scene):
    """Replay of the planned simulation with controls and inspector."""

    SPEEDS = (0.4, 0.7, 1.2, 2.0, 4.0)
    STEP_SPEED = 3.0
    LABEL_LIMIT = 60
    DRONE_LABEL_ROOM = 90
    ZONE_SIZE = 44

    def __init__(
        self, assets: Assets, backdrop: Backdrop, drone_map: DroneMap,
        moves: list[Move], title: str
    ) -> None:
        """Prepare the playback state and the first layout.

        Args:
            assets: Loaded assets.
            backdrop: Animated background.
            drone_map: The parsed map.
            moves: The planned moves.
            title: Name shown in the side panel.
        """
        super().__init__(assets, backdrop)
        self.map = drone_map
        self.moves = moves
        self.title = title
        self.time = 0.0
        self.target: float | None = None
        self.paused = False
        self.speed = 1
        self.hover: Selection | None = None
        self.pinned: Selection | None = None
        self._frame = 0.0
        self._points: dict[int, Vector2] = {}
        self._usage_at: dict[str, tuple[int, int]] = {}
        self._fit(SIZE)

    def _fit(self, size: tuple[int, int]) -> None:
        """Lay out panel, map and sprite sizes for a window size.

        Args:
            size: Window size in pixels.
        """
        self._size = size
        width, height = size
        self.panel = pg.Rect(width - self.px(290), self.px(70),
                             self.px(270), height - self.px(120))
        margin = self.px(70)
        area = pg.Rect(margin, self.px(80), self.panel.left - 2 * margin,
                       height - self.px(190))
        self.layout = MapLayout(self.map, area, self.px(16))
        self.zone_px = max(12, min(self.px(self.ZONE_SIZE),
                                   round(self.layout.spacing * 0.6)))
        self.drone_px = max(10, round(self.zone_px * 0.78))
        self.drone_labels = (
            self.map.nb_drones <= self.LABEL_LIMIT
            and self.layout.spacing >= self.px(self.DRONE_LABEL_ROOM))
        self.replay = Replay(self.map, self.moves, self.layout)
        self.inspector = Inspector(self.map, self.replay)
        self._network = self._draw_network(size)

    def handle(self, event: pg.event.Event) -> None:
        """Handle the playback keys and clicks.

        Args:
            event: The pygame event.
        """
        if event.type == pg.MOUSEBUTTONDOWN and event.button == 1:
            self.pinned = None if self.hover == self.pinned else self.hover
            return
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

    def _usage(self, zone: Zone, used: int) -> str:
        """Return the occupancy label of a zone.

        Args:
            zone: The zone.
            used: Drones inside.

        Returns:
            'n delivered', 'n waiting' or 'used/max'.
        """
        if zone.name == self.map.end.name:
            return f"{used} delivered"
        if zone.is_unlimited:
            return f"{used} waiting"
        return f"{used}/{zone.max_drones}"

    def _label_rect(
        self, text: str, anchor: str, pos: tuple[float, float]
    ) -> pg.Rect:
        """Return where a small label would be drawn.

        Args:
            text: Label text.
            anchor: Rect attribute to place.
            pos: Position of the anchor.

        Returns:
            The label rectangle, including its shadow.
        """
        width, height = self.assets.small.size(text)
        shadow = max(1, self.px(2))
        rect = pg.Rect(0, 0, width + shadow, height + shadow)
        setattr(rect, anchor, (round(pos[0]), round(pos[1])))
        return rect

    def _draw_network(self, size: tuple[int, int]) -> pg.Surface:
        """Draw zones, connections and the labels that fit, once.

        A label is only drawn when it overlaps no zone and no other label.
        Start and end are always labelled, before all other zones.

        Args:
            size: Window size in pixels.

        Returns:
            A transparent surface with the static network.
        """
        surface = pg.Surface(size, pg.SRCALPHA)
        scale = self.zone_px / self.ZONE_SIZE
        for link in self.map.connections:
            width = max(1, round((2 + min(link.max_link_capacity, 4)) * scale))
            pg.draw.line(surface, "white", self.layout.point(link.zone_a),
                         self.layout.point(link.zone_b), width)
        half = self.zone_px / 2
        below = half
        if self.drone_labels:
            below = max(half, self.layout.ring + self.drone_px * 0.35
                        + self.assets.small.get_height())
        taken: list[pg.Rect] = []
        for zone in self.map.zones.values():
            point = self.layout.point(zone.name)
            sprite = self.assets.zone_sprite(zone.color, self.zone_px)
            taken.append(surface.blit(sprite, sprite.get_rect(center=point)))
            if zone.zone_type.is_blocked:
                arm = self.zone_px * 0.32
                for sx, sy in ((1, 1), (1, -1)):
                    pg.draw.line(surface, "red3", point - (arm * sx, arm * sy),
                                 point + (arm * sx, arm * sy),
                                 max(2, round(4 * scale)))
        bounds = surface.get_rect()
        self._usage_at = {}
        gap = self.px(2)
        ordered = sorted(self.map.zones.values(),
                         key=lambda zone: zone.role is ZoneRole.HUB)
        for zone in ordered:
            point = self.layout.point(zone.name)
            name = self._label_rect(zone.name, "midtop",
                                    (point.x, point.y + below + gap))
            usage = self._label_rect(
                self._usage(zone, self.map.nb_drones), "midtop",
                name.midbottom)
            if zone.is_unlimited or self._is_free([name, usage], taken,
                                                  bounds):
                taken += [name, usage]
                self.text(surface, self.assets.small, zone.name, "topleft",
                          name.topleft)
                self._usage_at[zone.name] = usage.midtop
            if zone.zone_type is ZoneType.NORMAL:
                continue
            kind = zone.zone_type.value
            above = self._label_rect(kind, "midbottom",
                                     (point.x, point.y - half - gap))
            if self._is_free([above], taken, bounds):
                taken.append(above)
                self.text(surface, self.assets.small, kind, "topleft",
                          above.topleft, "gold")
            else:
                self.text(surface, self.assets.small, kind[0].upper(),
                          "center", (point.x + half, point.y - half), "gold")
        return surface

    @staticmethod
    def _is_free(
        rects: list[pg.Rect], taken: list[pg.Rect], bounds: pg.Rect
    ) -> bool:
        """Check that labels stay on screen and overlap nothing.

        Args:
            rects: Label rectangles to test.
            taken: Rectangles already in use.
            bounds: Screen rectangle.

        Returns:
            True if every rectangle is free.
        """
        return all(bounds.contains(rect) and rect.collidelist(taken) == -1
                   for rect in rects)

    def draw(self, surface: pg.Surface) -> None:
        """Draw the map, the drones, the panel and the tooltip.

        Args:
            surface: Target surface.
        """
        super().draw(surface)
        if surface.get_size() != self._size:
            self._fit(surface.get_size())
        surface.blit(self._network, (0, 0))
        turn = Replay.shown_turn(self.time)
        self._draw_capacities(surface, turn)
        for selection in (self.pinned, self.hover):
            if isinstance(selection, int):
                self.inspector.draw_route(surface, self.layout, selection,
                                          turn, max(3, self.zone_px // 8))
        self._draw_drones(surface)
        self.hover = self._pick()
        self._draw_marks(surface)
        self._draw_panel(surface, turn)
        if self.hover is not None and self.hover != self.pinned:
            self._draw_tooltip(surface,
                               self.inspector.lines(self.hover, turn))

    def _draw_capacities(self, surface: pg.Surface, turn: int) -> None:
        """Draw the occupancy label of every labelled zone.

        Args:
            surface: Target surface.
            turn: Turn shown.
        """
        occupancy = self.replay.occupancy(turn)
        for name, pos in self._usage_at.items():
            label = self._usage(self.map.zones[name], occupancy.get(name, 0))
            self.text(surface, self.assets.small, label, "midtop", pos,
                      "lightcyan")

    def _draw_drones(self, surface: pg.Surface) -> None:
        """Draw every visible drone and remember where it is.

        Args:
            surface: Target surface.
        """
        frames = self.assets.drone_frames(self.drone_px)
        sprite = frames[int(self._frame) % len(frames)]
        self._points = {}
        for drone in self.replay.drones:
            if self.replay.is_hidden(drone, self.time):
                continue
            point = self.replay.position(drone, self.time)
            self._points[drone] = point
            surface.blit(sprite, sprite.get_rect(center=point))
            if self.drone_labels:
                self.text(surface, self.assets.small, f"D{drone}",
                          "midtop", (point.x, point.y + self.drone_px * 0.35))

    def _pick(self) -> Selection | None:
        """Find the drone or zone under the mouse.

        Drones win over zones, because they are drawn on top.

        Returns:
            Drone id, zone name, or None.
        """
        if not pg.mouse.get_focused():
            return None
        mouse = Vector2(pg.mouse.get_pos())
        if self.panel.collidepoint(mouse):
            return None
        drone = self._nearest(self._points, mouse, self.drone_px * 0.45)
        if drone is not None:
            return drone
        return self._nearest(self.layout.points, mouse, self.zone_px * 0.75)

    @staticmethod
    def _nearest(
        points: Mapping[Key, Vector2], mouse: Vector2, reach: float
    ) -> Key | None:
        """Return the point closest to the mouse within a reach.

        Args:
            points: Positions by key.
            mouse: Mouse position.
            reach: Largest distance that counts.

        Returns:
            The key of the closest point, or None.
        """
        best: Key | None = None
        for key, point in points.items():
            distance = mouse.distance_to(point)
            if distance <= reach:
                best, reach = key, distance
        return best

    def _draw_marks(self, surface: pg.Surface) -> None:
        """Ring the hovered and the pinned object.

        Args:
            surface: Target surface.
        """
        for selection, color in ((self.hover, "white"), (self.pinned, AHEAD)):
            if selection is None:
                continue
            if isinstance(selection, int):
                point = self._points.get(selection)
                radius = self.drone_px * 0.6
            else:
                point = self.layout.point(selection)
                radius = self.zone_px * 0.65
            if point is not None:
                pg.draw.circle(surface, color, point, radius,
                               max(2, self.px(2)))

    def _clip(self, font: pg.font.Font, text: str, width: int) -> str:
        """Shorten a text with '..' until it fits a width.

        Args:
            font: Font the text is drawn in.
            text: Text to fit.
            width: Available pixels.

        Returns:
            The text, shortened if needed.
        """
        if font.size(text)[0] <= width:
            return text
        while len(text) > 1 and font.size(text + "..")[0] > width:
            text = text[:-1]
        return text + ".."

    def _draw_panel(self, surface: pg.Surface, turn: int) -> None:
        """Draw the side panel, the pinned details and the key help.

        Args:
            surface: Target surface.
            turn: Turn shown.
        """
        panel = self.panel
        self.box(surface, panel, PANEL_FILL)
        x, y = panel.left + self.px(16), panel.top + self.px(12)
        width = panel.width - self.px(32)
        gap = self.px(6)
        state = "paused" if self.paused else (
            f"{self.SPEEDS[self.speed]} turns/s")
        lines = [
            (self.assets.big, self.title, "white"),
            (self.assets.font, f"Turn {turn} / {self.replay.turns}", "white"),
            (self.assets.font, f"Drones {self.map.nb_drones}   {state}",
             "white"),
        ]
        if self.pinned is not None:
            info = self.inspector.lines(self.pinned, turn)
            lines.append((self.assets.font, info[0], AHEAD))
            lines += [(self.assets.small, line, "white") for line in info[1:]]
        for font, line, color in lines:
            line = self._clip(font, line, width)
            y = self.text(surface, font, line, "topleft", (x, y),
                          color).bottom + gap
        y += gap
        small = self.assets.small
        room = max(0, (panel.bottom - self.px(12) - y)
                   // (small.get_height() + gap))
        tokens = self.replay.tokens.get(turn, [])
        if len(tokens) > room:
            tokens = tokens[:max(0, room - 1)] + [
                f"+{len(tokens) - room + 1} more"]
        for token in tokens:
            token = self._clip(small, token, width)
            y = self.text(surface, small, token, "topleft",
                          (x, y)).bottom + gap
        self.text(surface, small,
                  "Space pause   Left/Right step   Up/Down speed   "
                  "Click pin   F fullscreen   R restart   Esc quit",
                  "bottomleft",
                  (self.px(20), surface.get_height() - self.px(12)))

    def _draw_tooltip(self, surface: pg.Surface, lines: list[str]) -> None:
        """Draw a box with details next to the mouse.

        Args:
            surface: Target surface.
            lines: Heading and detail lines.
        """
        rows = [(self.assets.font, lines[0])]
        rows += [(self.assets.small, line) for line in lines[1:]]
        pad = self.px(8)
        rect = pg.Rect(0, 0,
                       max(font.size(line)[0] for font, line in rows)
                       + 2 * pad,
                       sum(font.get_linesize() for font, _ in rows) + 2 * pad)
        rect.topleft = Vector2(pg.mouse.get_pos()) + (self.px(16),
                                                      self.px(16))
        rect.clamp_ip(surface.get_rect())
        self.box(surface, rect, TIP_FILL)
        y = rect.top + pad
        for font, line in rows:
            self.text(surface, font, line, "topleft", (rect.left + pad, y))
            y += font.get_linesize()
