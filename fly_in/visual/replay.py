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
    CROWD = 3
    """Most drones shown waiting at the start or delivered at the end."""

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
    def slots(self, turn: int) -> dict[int, int]:
        """Number the drones inside each zone on a turn.

        Args:
            turn: Turn number.

        Returns:
            Index of every drone among the drones of its zone, in drone
            order. Drones on a connection have no slot.
        """
        taken: dict[str, int] = {}
        slots: dict[int, int] = {}
        for drone, (origin, target) in self.places(turn).items():
            if origin == target:
                slots[drone] = taken.get(target, 0)
                taken[target] = slots[drone] + 1
        return slots

    def is_crowded(self, zone: str) -> bool:
        """Whether a zone can hold more drones than are shown.

        Args:
            zone: Zone name.

        Returns:
            True for the start and the end zone.
        """
        return zone in (self.map.start.name, self.map.end.name)

    @lru_cache(maxsize=4)
    def points(self, turn: int) -> dict[int, Vector2]:
        """Return the screen position of every drone on a turn.

        In the start and end zone only CROWD drones get a place on the
        ring, the others wait stacked in the center.

        Args:
            turn: Turn number.

        Returns:
            Position per drone id.
        """
        count = self.occupancy(turn)
        slots = self.slots(turn)
        points: dict[int, Vector2] = {}
        for drone, (origin, target) in self.places(turn).items():
            if origin != target:
                points[drone] = self.layout.midpoint(origin, target)
                continue
            slot, total = slots[drone], count[target]
            if self.is_crowded(target):
                total = min(total, self.CROWD)
                if slot >= self.CROWD:
                    points[drone] = self.layout.point(target)
                    continue
            points[drone] = self.layout.spot(target, slot, total)
        return points

    def _is_stacked(self, drone: int, turn: int) -> bool:
        """Whether a drone waits unseen in the start or end stack.

        Args:
            drone: Drone id.
            turn: Turn number.

        Returns:
            True if the drone is in the start or end zone beyond CROWD.
        """
        origin, target = self.place(drone, turn)
        return (origin == target and self.is_crowded(target)
                and self.slots(turn)[drone] >= self.CROWD)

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

        Only drones stacked in the start or end zone on both sides of the
        time are hidden, so leaving and arriving drones stay visible.

        Args:
            drone: Drone id.
            time: Time in turns.

        Returns:
            True if the drone is hidden.
        """
        return (self._is_stacked(drone, min(int(time), self.turns))
                and self._is_stacked(drone, Replay.shown_turn(time)))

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
