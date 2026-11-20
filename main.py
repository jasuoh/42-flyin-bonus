import argparse
import sys

from fly_in.errors import FlyInError
from fly_in.graph import Graph
from fly_in.parsing import MapParser
from fly_in.routing import SpaceTimeAStar, TurnPrinter
from fly_in.routing.move import Move


class FlyInApp:
    def __init__(self) -> None:
        self._arguments = argparse.ArgumentParser(
            prog="fly-in",
            description="Route drones from the start to the end zone.",
        )
        self._arguments.add_argument("map", help="path of the map file")

    def run(self, argv: list[str]) -> int:
        options = self._arguments.parse_args(argv)
        try:
            graph = Graph(MapParser().parse_file(options.map))
            graph.check_solvable()
            moves = self._best_plan(graph)
        except FlyInError as error:
            print(f"Error: {error}", file=sys.stderr)
            return 1
        for line in TurnPrinter().lines(moves):
            print(line)
        return 0

    def _best_plan(self, graph: Graph) -> list[Move]:
        with_priority = SpaceTimeAStar(graph, prefer_priority=True).plan()
        without = SpaceTimeAStar(graph, prefer_priority=False).plan()
        if self._turns(without) < self._turns(with_priority):
            return without
        return with_priority

    def _turns(self, moves: list[Move]) -> int:
        return max(move.arrival for move in moves)


def main() -> None:
    sys.exit(FlyInApp().run(sys.argv[1:]))


if __name__ == "__main__":
    main()
