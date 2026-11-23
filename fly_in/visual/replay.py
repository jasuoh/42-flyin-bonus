"""Where every drone is at any point in time."""

import math
from functools import lru_cache

from pygame import Vector2

from fly_in.models import DroneMap
from fly_in.routing import Move, RoutePlanner, TurnPrinter
from fly_in.visual.layout import MapLayout

Place = tuple[str, str]


class Replay:
    """Answers position questions about a planned simulation."""

    MOVE_SHARE = 0.75

    def __init__(
        self, drone_map: DroneMap, moves: list[Move], layout: MapLayout
    ) -> None:
        """Index the moves by drone.

        Args:
            drone_map: The parsed map.
            moves: The planned moves.
            layout: Screen layout of the map.
        """
        self.map = drone_map
        self.layout = layout
        self.turns = RoutePlanner.turns(moves)
        self.tokens = TurnPrinter().tokens(moves)
        self.drones = list(range(1, drone_map.nb_drones + 1))
        self._moves: dict[int, list[Move]] = {d: [] for d in self.drones}
        for move in sorted(moves, key=lambda move: move.departure):
            self._moves[move.drone].append(move)

    def place(self, drone: int, turn: int) -> Place:
        """Return where a drone is at the end of a turn.

        Args:
            drone: Drone id.
            turn: Turn number.

        Returns:
            (origin, target): equal while in a zone, different while on
            the connection to a restricted zone.
        """
        start = self.map.start.name
        place = (start, start)
        for move in self._moves[drone]:
            if move.departure > turn:
                break
            if turn < move.arrival:
                place = (move.origin, move.target)
            else:
                place = (move.target, move.target)
        return place

    def route(self, drone: int) -> list[Move]:
        """Return the moves of one drone in order.

        Args:
            drone: Drone id.

        Returns:
            A copy of the drone's moves, sorted by departure.
        """
        return list(self._moves[drone])

    def drones_in(self, zone: str, turn: int) -> list[int]:
        """Return the drones inside a zone at the end of a turn.

        Args:
            zone: Zone name.
            turn: Turn number.

        Returns:
            Drone ids, drones on a connection are not counted.
        """
        return [drone for drone, place in self.places(turn).items()
                if place == (zone, zone)]

    @lru_cache(maxsize=4)
    def places(self, turn: int) -> dict[int, Place]:
        """Return the place of every drone on a turn.

        Args:
            turn: Turn number.

        Returns:
            Place per drone id.
        """
        return {drone: self.place(drone, turn) for drone in self.drones}

    def occupancy(self, turn: int) -> dict[str, int]:
        """Count the drones in each zone on a turn.

        Args:
            turn: Turn number.

        Returns:
            Number of drones per zone name.
        """
        count: dict[str, int] = {}
        for origin, target in self.places(turn).values():
            if origin == target:
                count[target] = count.get(target, 0) + 1
        return count

    @lru_cache(maxsize=4)
    def points(self, turn: int) -> dict[int, Vector2]:
        """Return the screen position of every drone on a turn.

        Args:
            turn: Turn number.

        Returns:
            Position per drone id.
        """
        places = self.places(turn)
        count = self.occupancy(turn)
        slots: dict[str, int] = {}
        points: dict[int, Vector2] = {}
        for drone, (origin, target) in places.items():
            if origin != target:
                points[drone] = self.layout.midpoint(origin, target)
                continue
            slot = slots.get(target, 0)
            slots[target] = slot + 1
            points[drone] = self.layout.spot(target, slot, count[target])
        return points

    def position(self, drone: int, time: float) -> Vector2:
        """Return the animated position of a drone.

        Args:
            drone: Drone id.
            time: Time in turns, may be fractional.

        Returns:
            The eased position between the two surrounding turns.
        """
        turn = min(int(time), self.turns)
        start = self.points(turn)[drone]
        if turn >= self.turns:
            return start
        end = self.points(turn + 1)[drone]
        return start.lerp(end, self.ease(time - turn))

    def is_hidden(self, drone: int, time: float) -> bool:
        """Whether a drone should not be drawn.

        Drones still waiting at the start or already delivered are hidden.

        Args:
            drone: Drone id.
            time: Time in turns.

        Returns:
            True if the drone is hidden.
        """
        start, end = self.map.start.name, self.map.end.name
        before = self.place(drone, int(time))
        after = self.place(drone, Replay.shown_turn(time))
        return before == (end, end) or after == (start, start)

    def ease(self, fraction: float) -> float:
        """Smoothstep easing of the movement within a turn.

        Args:
            fraction: Progress inside the turn, 0 to 1.

        Returns:
            Eased progress, 0 to 1.
        """
        step = min(1.0, max(0.0, fraction / self.MOVE_SHARE))
        return step * step * (3 - 2 * step)

    @staticmethod
    def shown_turn(time: float) -> int:
        """Return the turn number shown for a time.

        Args:
            time: Time in turns.

        Returns:
            The turn the drones are moving into.
        """
        return math.ceil(time - 1e-9)
