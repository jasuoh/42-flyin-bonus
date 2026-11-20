from fly_in.graph import Graph


class Reservations:
    def __init__(self, graph: Graph) -> None:
        self._graph = graph
        self._zones: dict[tuple[str, int], int] = {}
        self._links: dict[tuple[frozenset[str], int], int] = {}

    def zone_free(self, name: str, turn: int) -> bool:
        if self._graph.zone(name).is_unlimited:
            return True
        used = self._zones.get((name, turn), 0)
        return used < self._graph.capacity(name)

    def link_free(self, origin: str, target: str, turn: int) -> bool:
        link = self._graph.link(origin, target)
        return self._links.get((link.key, turn), 0) < link.max_link_capacity

    def arrival(self, origin: str, target: str, departure: int) -> int | None:
        if not self.link_free(origin, target, departure):
            return None
        arrival = departure + self._graph.zone(target).zone_type.cost - 1
        if not self.zone_free(target, arrival):
            return None
        return arrival

    def book_stay(self, name: str, turn: int) -> None:
        if not self._graph.zone(name).is_unlimited:
            self._zones[(name, turn)] = self._zones.get((name, turn), 0) + 1

    def book_departure(self, origin: str, target: str, turn: int) -> None:
        key = (self._graph.link(origin, target).key, turn)
        self._links[key] = self._links.get(key, 0) + 1
