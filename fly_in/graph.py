from collections import deque

from fly_in.errors import UnsolvableMapError
from fly_in.models import Connection, DroneMap, Zone


class Graph:
    def __init__(self, drone_map: DroneMap) -> None:
        self.map = drone_map
        self._links: dict[frozenset[str], Connection] = {}
        self._neighbours: dict[str, list[str]] = {
            name: [] for name in drone_map.zones
        }
        for connection in drone_map.connections:
            self._add(connection)

    def _add(self, connection: Connection) -> None:
        self._links[connection.key] = connection
        zone_a = self.map.zones[connection.zone_a]
        zone_b = self.map.zones[connection.zone_b]
        if zone_a.zone_type.is_blocked or zone_b.zone_type.is_blocked:
            return
        self._neighbours[zone_a.name].append(zone_b.name)
        self._neighbours[zone_b.name].append(zone_a.name)

    def zone(self, name: str) -> Zone:
        return self.map.zones[name]

    def neighbours(self, name: str) -> list[str]:
        return self._neighbours[name]

    def link(self, zone_a: str, zone_b: str) -> Connection:
        return self._links[frozenset((zone_a, zone_b))]

    def capacity(self, name: str) -> int:
        zone = self.zone(name)
        if zone.is_unlimited:
            return self.map.nb_drones
        return zone.max_drones

    def reachable_from_start(self) -> set[str]:
        seen = {self.map.start.name}
        queue = deque([self.map.start.name])
        while queue:
            current = queue.popleft()
            for neighbour in self._neighbours[current]:
                if neighbour not in seen:
                    seen.add(neighbour)
                    queue.append(neighbour)
        return seen

    def check_solvable(self) -> None:
        if self.map.end.name not in self.reachable_from_start():
            raise UnsolvableMapError(
                f"no path from '{self.map.start.name}' to "
                f"'{self.map.end.name}' (blocked zones cannot be entered)"
            )
