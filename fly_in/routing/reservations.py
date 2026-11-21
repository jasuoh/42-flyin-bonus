"""Reservation table of zones and connections over time."""

from fly_in.graph import Graph


class Reservations:
    """Who uses which zone and connection on which turn.

    Every planned drone books its path here, so later drones can plan
    around it.
    """

    def __init__(self, graph: Graph) -> None:
        """Create an empty table.

        Args:
            graph: Graph of the map, for capacities.
        """
        self._graph = graph
        self._zones: dict[tuple[str, int], int] = {}
        self._links: dict[tuple[frozenset[str], int], int] = {}

    def zone_free(self, name: str, turn: int) -> bool:
        """Whether a zone has room on a turn.

        Args:
            name: Zone name.
            turn: Turn to check.

        Returns:
            True if one more drone fits.
        """
        if self._graph.zone(name).is_unlimited:
            return True
        used = self._zones.get((name, turn), 0)
        return used < self._graph.capacity(name)

    def link_free(self, origin: str, target: str, turn: int) -> bool:
        """Whether a connection has room on a turn.

        Args:
            origin: Zone the drone leaves.
            target: Zone the drone flies to.
            turn: Departure turn.

        Returns:
            True if one more drone may start on it.
        """
        link = self._graph.link(origin, target)
        return self._links.get((link.key, turn), 0) < link.max_link_capacity

    def arrival(self, origin: str, target: str, departure: int) -> int | None:
        """Check a move and compute its arrival turn.

        The connection must have room on the departure turn and the target
        zone on the arrival turn. A restricted target arrives one turn later.

        Args:
            origin: Zone the drone leaves.
            target: Zone the drone flies to.
            departure: Turn the drone leaves.

        Returns:
            The arrival turn, or None if the move is not allowed.
        """
        if not self.link_free(origin, target, departure):
            return None
        arrival = departure + self._graph.zone(target).zone_type.cost - 1
        if not self.zone_free(target, arrival):
            return None
        return arrival

    def book_stay(self, name: str, turn: int) -> None:
        """Book a place in a zone for one turn.

        Args:
            name: Zone name.
            turn: Turn the drone is in the zone.
        """
        if not self._graph.zone(name).is_unlimited:
            self._zones[(name, turn)] = self._zones.get((name, turn), 0) + 1

    def book_departure(self, origin: str, target: str, turn: int) -> None:
        """Book a connection for a departure.

        Args:
            origin: Zone the drone leaves.
            target: Zone the drone flies to.
            turn: Departure turn.
        """
        key = (self._graph.link(origin, target).key, turn)
        self._links[key] = self._links.get(key, 0) + 1
