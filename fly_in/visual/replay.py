import math
from functools import lru_cache

from pygame import Vector2

from fly_in.models import DroneMap
from fly_in.routing import Move, RoutePlanner, TurnPrinter
from fly_in.visual.layout import MapLayout

Place = tuple[str, str]


class Replay:
    MOVE_SHARE = 0.75

    def __init__(
        self, drone_map: DroneMap, moves: list[Move], layout: MapLayout
    ) -> None:
        self.map = drone_map
        self.layout = layout
        self.turns = RoutePlanner.turns(moves)
        self.tokens = TurnPrinter().tokens(moves)
        self.drones = list(range(1, drone_map.nb_drones + 1))
        self._moves: dict[int, list[Move]] = {d: [] for d in self.drones}
        for move in sorted(moves, key=lambda move: move.departure):
            self._moves[move.drone].append(move)

    def place(self, drone: int, turn: int) -> Place:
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

    @lru_cache(maxsize=4)
    def places(self, turn: int) -> dict[int, Place]:
        return {drone: self.place(drone, turn) for drone in self.drones}

    def occupancy(self, turn: int) -> dict[str, int]:
        count: dict[str, int] = {}
        for origin, target in self.places(turn).values():
            if origin == target:
                count[target] = count.get(target, 0) + 1
        return count

    @lru_cache(maxsize=4)
    def points(self, turn: int) -> dict[int, Vector2]:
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
        turn = min(int(time), self.turns)
        start = self.points(turn)[drone]
        if turn >= self.turns:
            return start
        end = self.points(turn + 1)[drone]
        return start.lerp(end, self.ease(time - turn))

    def is_hidden(self, drone: int, time: float) -> bool:
        start, end = self.map.start.name, self.map.end.name
        before = self.place(drone, int(time))
        after = self.place(drone, Replay.shown_turn(time))
        return before == (end, end) or after == (start, start)

    def ease(self, fraction: float) -> float:
        step = min(1.0, max(0.0, fraction / self.MOVE_SHARE))
        return step * step * (3 - 2 * step)

    @staticmethod
    def shown_turn(time: float) -> int:
        return math.ceil(time - 1e-9)
