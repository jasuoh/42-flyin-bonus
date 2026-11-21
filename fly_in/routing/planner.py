"""Top-level planner that picks the best A* run."""

from fly_in.graph import Graph
from fly_in.routing.astar import SpaceTimeAStar
from fly_in.routing.move import Move


class RoutePlanner:
    """Plans the routes of all drones of a map."""

    def plan(self, graph: Graph) -> list[Move]:
        """Plan every drone of the map.

        Runs the A* once with and once without the priority tie-break and
        keeps the plan that needs fewer turns.

        Args:
            graph: Graph of the map.

        Returns:
            The moves of the best plan.

        Raises:
            UnsolvableMapError: If the end hub cannot be reached.
        """
        graph.check_solvable()
        with_priority = SpaceTimeAStar(graph, prefer_priority=True).plan()
        without = SpaceTimeAStar(graph, prefer_priority=False).plan()
        if self.turns(without) < self.turns(with_priority):
            return without
        return with_priority

    @staticmethod
    def turns(moves: list[Move]) -> int:
        """Count the turns a plan needs.

        Args:
            moves: Moves of a plan.

        Returns:
            The turn of the last arrival, 0 for an empty plan.
        """
        return max((move.arrival for move in moves), default=0)
