from fly_in.graph import Graph
from fly_in.routing.astar import SpaceTimeAStar
from fly_in.routing.move import Move


class RoutePlanner:
    def plan(self, graph: Graph) -> list[Move]:
        graph.check_solvable()
        with_priority = SpaceTimeAStar(graph, prefer_priority=True).plan()
        without = SpaceTimeAStar(graph, prefer_priority=False).plan()
        if self.turns(without) < self.turns(with_priority):
            return without
        return with_priority

    @staticmethod
    def turns(moves: list[Move]) -> int:
        return max((move.arrival for move in moves), default=0)
