"""Command line entry point of Fly-In."""

import argparse
import sys
from pathlib import Path

from fly_in.errors import FlyInError
from fly_in.graph import Graph
from fly_in.parsing import MapParser
from fly_in.routing import RoutePlanner, TurnPrinter


class FlyInApp:
    """Command line application: parse, plan, print, show."""

    def __init__(self) -> None:
        """Set up the argument parser."""
        self._arguments = argparse.ArgumentParser(
            prog="fly-in",
            description="Route drones from the start to the end zone.",
        )
        self._arguments.add_argument("map", help="path of the map file")
        self._arguments.add_argument("--visual", action="store_true",
                                     help="open the graphical view")

    def run(self, argv: list[str]) -> int:
        """Run the program on the given arguments.

        Args:
            argv: Command line arguments without the program name.

        Returns:
            0 on success, 1 if the map is invalid or unsolvable.
        """
        options = self._arguments.parse_args(argv)
        try:
            drone_map = MapParser().parse_file(options.map)
            moves = RoutePlanner().plan(Graph(drone_map))
        except FlyInError as error:
            print(f"Error: {error}", file=sys.stderr)
            return 1
        for line in TurnPrinter().lines(moves):
            print(line)
        if options.visual:
            from fly_in.visual import VisualApp
            VisualApp().run(drone_map, moves, Path(options.map).stem)
        return 0


def main() -> None:
    """Run the application and exit with its status code."""
    sys.exit(FlyInApp().run(sys.argv[1:]))


if __name__ == "__main__":
    main()
