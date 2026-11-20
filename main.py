import argparse
import sys

from fly_in.errors import FlyInError
from fly_in.graph import Graph
from fly_in.models import DroneMap
from fly_in.parsing import MapParser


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
            drone_map = MapParser().parse_file(options.map)
            Graph(drone_map).check_solvable()
        except FlyInError as error:
            print(f"Error: {error}", file=sys.stderr)
            return 1
        self._print_summary(drone_map)
        return 0

    def _print_summary(self, drone_map: DroneMap) -> None:
        print(
            f"{drone_map.nb_drones} drones, {len(drone_map.zones)} zones, "
            f"{len(drone_map.connections)} connections: "
            f"{drone_map.start.name} -> {drone_map.end.name}"
        )


def main() -> None:
    sys.exit(FlyInApp().run(sys.argv[1:]))


if __name__ == "__main__":
    main()
