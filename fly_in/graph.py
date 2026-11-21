"""Graph view of a map, used by the planner."""

from collections import deque

from fly_in.errors import UnsolvableMapError
from fly_in.models import Connection, DroneMap, Zone


class Graph:
    """Adjacency lists and lookups over a DroneMap."""

    def __init__(self, drone_map: DroneMap) -> None:
        """Build the adjacency lists.

        Args:
            drone_map: The parsed map.
        """
        self.map = drone_map
        self._links: dict[frozenset[str], Connection] = {}
        self._neighbours: dict[str, list[str]] = {
            name: [] for name in drone_map.zones
        }
        for connection in drone_map.connections:
            self._add(connection)

    def _add(self, connection: Connection) -> None:
        """Register a connection.

        Connections that touch a blocked zone are kept for lookups but are
        not added as neighbours, so no route can use them.

        Args:
            connection: The connection to add.
        """
        self._links[connection.key] = connection
        zone_a = self.map.zones[connection.zone_a]
        zone_b = self.map.zones[connection.zone_b]
        if zone_a.zone_type.is_blocked or zone_b.zone_type.is_blocked:
            return
        self._neighbours[zone_a.name].append(zone_b.name)
        self._neighbours[zone_b.name].append(zone_a.name)

    def zone(self, name: str) -> Zone:
        """Return the zone with the given name.

        Args:
            name: Zone name.

        Returns:
            The zone.
        """
        return self.map.zones[name]

    def neighbours(self, name: str) -> list[str]:
        """Return the zones reachable in one move.

        Args:
            name: Zone name.

        Returns:
            Names of the neighbouring zones, blocked zones excluded.
        """
        return self._neighbours[name]

    def link(self, zone_a: str, zone_b: str) -> Connection:
        """Return the connection between two zones.

        Args:
            zone_a: One end of the connection.
            zone_b: The other end.

        Returns:
            The connection, in either direction.
        """
        return self._links[frozenset((zone_a, zone_b))]

    def capacity(self, name: str) -> int:
        """Return how many drones a zone can hold per turn.

        Args:
            name: Zone name.

        Returns:
            max_drones for hubs, the number of drones for start and end.
        """
        zone = self.zone(name)
        if zone.is_unlimited:
            return self.map.nb_drones
        return zone.max_drones

    def reachable_from_start(self) -> set[str]:
        """Find every zone reachable from the start.

        Returns:
            Names of all zones a breadth-first search reaches.
        """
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
        """Make sure the end hub can be reached.

        Raises:
            UnsolvableMapError: If no path leads from start to end.
        """
        if self.map.end.name not in self.reachable_from_start():
            raise UnsolvableMapError(
                f"no path from '{self.map.start.name}' to "
                f"'{self.map.end.name}' (blocked zones cannot be entered)"
            )
