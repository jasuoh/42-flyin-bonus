"""Details about the drone or zone under the mouse."""

import pygame as pg

from fly_in.models import DroneMap, ZoneType
from fly_in.visual.layout import MapLayout
from fly_in.visual.replay import Replay

Selection = int | str
"""A drone id (int) or a zone name (str)."""

DONE = "mediumpurple3"
AHEAD = "darkorange"


class Inspector:
    """Describes drones and zones and draws the route of a drone."""

    ZONE_DRONES = 8

    def __init__(self, drone_map: DroneMap, replay: Replay) -> None:
        """Store the map and the replay to inspect.

        Args:
            drone_map: The parsed map.
            replay: Positions of the drones over time.
        """
        self.map = drone_map
        self.replay = replay

    def lines(self, selection: Selection, turn: int) -> list[str]:
        """Describe a drone or a zone.

        Args:
            selection: Drone id or zone name.
            turn: Turn shown.

        Returns:
            Text lines, the first one is the heading.
        """
        if isinstance(selection, int):
            return self._drone_lines(selection, turn)
        return self._zone_lines(selection, turn)

    def _drone_lines(self, drone: int, turn: int) -> list[str]:
        """Describe where a drone is and where it goes.

        Args:
            drone: Drone id.
            turn: Turn shown.

        Returns:
            Heading, state, next move and route summary.
        """
        moves = self.replay.route(drone)
        start, end = self.map.start.name, self.map.end.name
        origin, target = self.replay.place(drone, turn)
        if target == end and origin == end:
            state = "delivered"
        elif origin != target:
            state = f"flying {origin} > {target}"
        elif origin == start:
            state = "waiting at start"
        else:
            state = f"in {origin}"
        lines = [f"Drone D{drone}", state]
        upcoming = next((move for move in moves if move.arrival > turn), None)
        if upcoming is not None:
            lines.append(f"next {upcoming.target} on turn {upcoming.arrival}")
        if moves:
            finish = moves[-1].arrival
            busy = sum(move.arrival - move.departure + 1 for move in moves)
            lines.append(f"arrives turn {finish}   waits {finish - busy}")
            lines.append(f"{len(moves)} moves")
        return lines

    def _zone_lines(self, name: str, turn: int) -> list[str]:
        """Describe a zone and the drones inside.

        Args:
            name: Zone name.
            turn: Turn shown.

        Returns:
            Heading, type, occupancy and drone ids.
        """
        zone = self.map.zones[name]
        drones = self.replay.drones_in(name, turn)
        if zone.is_unlimited:
            usage = f"{len(drones)} drones"
        else:
            usage = f"{len(drones)}/{zone.max_drones} drones"
        lines = [f"Zone {name}", f"{zone.zone_type.value}   {usage}"]
        if zone.zone_type is ZoneType.RESTRICTED:
            lines.append("entering takes 2 turns")
        if drones:
            shown = " ".join(f"D{d}" for d in drones[:self.ZONE_DRONES])
            extra = len(drones) - self.ZONE_DRONES
            lines.append(shown + (f" +{extra}" if extra > 0 else ""))
        return lines

    def draw_route(
        self, surface: pg.Surface, layout: MapLayout, drone: int,
        turn: int, width: int
    ) -> None:
        """Draw the path of a drone, flown part dim, rest bright.

        Args:
            surface: Target surface.
            layout: Screen layout of the map.
            drone: Drone id.
            turn: Turn shown.
            width: Line width of the upcoming part.
        """
        for move in self.replay.route(drone):
            flown = move.arrival <= turn
            pg.draw.line(surface, DONE if flown else AHEAD,
                         layout.point(move.origin), layout.point(move.target),
                         max(2, width // 2) if flown else width)
            if not flown:
                pg.draw.circle(surface, AHEAD, layout.point(move.target),
                               max(3, width))
