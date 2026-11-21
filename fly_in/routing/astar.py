"""Space-time A* that plans the drones one after another."""

import heapq

from fly_in.errors import UnsolvableMapError
from fly_in.graph import Graph
from fly_in.models import ZoneType
from fly_in.routing.move import Move
from fly_in.routing.reservations import Reservations

State = tuple[str, int]


class SpaceTimeAStar:
    """Cooperative space-time A* over (zone, turn) states.

    Each drone searches the fastest path through zones and turns that
    are still free in the reservation table, then books that path.
    """

    def __init__(self, graph: Graph, prefer_priority: bool = True) -> None:
        """Prepare the heuristic and an empty reservation table.

        Args:
            graph: Graph of the map.
            prefer_priority: Prefer priority zones when routes tie.
        """
        self._graph = graph
        self._prefer_priority = prefer_priority
        self._start = graph.map.start.name
        self._end = graph.map.end.name
        self._reservations = Reservations(graph)
        self._remaining = self._turns_to_end()
        self._first_free: dict[str, int] = {
            name: 1 for name in graph.neighbours(self._start)
        }
        self._last_arrival = 0

    def plan(self) -> list[Move]:
        """Plan all drones, in order of their id.

        Returns:
            The moves of every drone.
        """
        moves: list[Move] = []
        for drone in range(1, self._graph.map.nb_drones + 1):
            moves.extend(self._plan_drone(drone))
        return moves

    def _turns_to_end(self) -> dict[str, int]:
        """Compute the heuristic with a backwards Dijkstra.

        Ignores other drones, so the result never overestimates.

        Returns:
            The minimum number of turns from each zone to the end hub.
            Zones that cannot reach the end are missing.
        """
        remaining = {self._end: 0}
        queue = [(0, self._end)]
        while queue:
            turns, name = heapq.heappop(queue)
            if turns > remaining[name]:
                continue
            step = self._graph.zone(name).zone_type.cost
            for neighbour in self._graph.neighbours(name):
                if turns + step < remaining.get(neighbour, turns + step + 1):
                    remaining[neighbour] = turns + step
                    heapq.heappush(queue, (turns + step, neighbour))
        return remaining

    def _plan_drone(self, drone: int) -> list[Move]:
        """Find and book the fastest path of one drone.

        Args:
            drone: Id of the drone.

        Returns:
            The moves of this drone.

        Raises:
            UnsolvableMapError: If no path exists within the horizon.
        """
        start: State = (self._start, 0)
        horizon = self._last_arrival + self._remaining[self._start]
        came_from: dict[State, State] = {}
        best: dict[State, tuple[int, int]] = {start: (0, 0)}
        done: set[State] = set()
        queue = [(self._remaining[self._start], (0, 0), 0, start)]
        counter = 0
        while queue:
            _, rank, _, state = heapq.heappop(queue)
            if state in done:
                continue
            done.add(state)
            if state[0] == self._end:
                return self._book(drone, state, came_from)
            for following in self._successors(state, horizon):
                new_rank = self._rank(rank, state, following)
                known = best.get(following)
                if following in done:
                    continue
                if known is not None and known <= new_rank:
                    continue
                best[following] = new_rank
                came_from[following] = state
                counter += 1
                estimate = following[1] + self._remaining[following[0]]
                heapq.heappush(queue, (estimate, new_rank, counter, following))
        raise UnsolvableMapError(f"no route found for drone D{drone}")

    def _rank(
        self, rank: tuple[int, int], state: State, following: State
    ) -> tuple[int, int]:
        """Compute the tie-break rank of a successor.

        Smaller is better: first fewer turns away from the start, then
        more priority zones.

        Args:
            rank: Rank of the current state.
            state: Current state.
            following: Successor state.

        Returns:
            The rank of the successor.
        """
        away, priority = rank
        if following[0] != self._start:
            away += following[1] - state[1]
        if self._prefer_priority and following[0] != state[0]:
            if self._graph.zone(following[0]).zone_type is ZoneType.PRIORITY:
                priority -= 1
        return away, priority

    def _successors(self, state: State, horizon: int) -> list[State]:
        """List the states reachable in one step.

        Args:
            state: Current (zone, turn).
            horizon: Latest allowed arrival at the end hub.

        Returns:
            Waiting and moving successors that respect the reservations.
        """
        zone, turn = state
        result: list[State] = []
        if zone == self._start:
            later = self._next_start_departure(turn + 2, horizon)
            if later is not None:
                result.append((zone, later - 1))
        elif self._reservations.zone_free(zone, turn + 1):
            result.append((zone, turn + 1))
        for neighbour in self._graph.neighbours(zone):
            if neighbour == self._start or neighbour not in self._remaining:
                continue
            arrival = self._reservations.arrival(zone, neighbour, turn + 1)
            if arrival is None:
                continue
            if arrival + self._remaining[neighbour] <= horizon:
                result.append((neighbour, arrival))
        return result

    def _next_start_departure(self, earliest: int, horizon: int) -> int | None:
        """Find the next free departure from the start.

        Args:
            earliest: Earliest departure turn to consider.
            horizon: Latest allowed turn.

        Returns:
            The earliest turn any exit of the start is free, or None.
        """
        best: int | None = None
        for neighbour in self._first_free:
            if neighbour not in self._remaining:
                continue
            turn = max(earliest, self._first_free_departure(neighbour))
            while turn <= horizon and self._reservations.arrival(
                self._start, neighbour, turn
            ) is None:
                turn += 1
            if turn <= horizon and (best is None or turn < best):
                best = turn
        return best

    def _first_free_departure(self, neighbour: str) -> int:
        """Find and cache the first free departure to an exit.

        Bookings are only ever added, so the cached turn can only grow.

        Args:
            neighbour: Zone next to the start.

        Returns:
            The first turn a drone may fly from the start to it.
        """
        turn = self._first_free[neighbour]
        while self._reservations.arrival(
            self._start, neighbour, turn
        ) is None:
            turn += 1
        self._first_free[neighbour] = turn
        return turn

    def _book(
        self, drone: int, goal: State, came_from: dict[State, State]
    ) -> list[Move]:
        """Turn a found path into moves and book it.

        Args:
            drone: Id of the drone.
            goal: The reached end state.
            came_from: Predecessor of every visited state.

        Returns:
            The moves along the path.
        """
        path = [goal]
        while path[-1] in came_from:
            path.append(came_from[path[-1]])
        path.reverse()
        moves: list[Move] = []
        for (zone, turn), (target, arrival) in zip(path, path[1:]):
            if zone == target:
                for waiting in range(turn + 1, arrival + 1):
                    self._reservations.book_stay(zone, waiting)
                continue
            self._reservations.book_departure(zone, target, turn + 1)
            self._reservations.book_stay(target, arrival)
            moves.append(Move(drone, zone, target, turn + 1, arrival))
        self._last_arrival = max(self._last_arrival, goal[1])
        return moves
