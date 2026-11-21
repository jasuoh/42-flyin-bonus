"""Immutable data model of a parsed map."""

from dataclasses import dataclass
from enum import Enum


class ZoneType(Enum):
    """Type of a zone, which sets its movement cost."""

    NORMAL = "normal"
    BLOCKED = "blocked"
    RESTRICTED = "restricted"
    PRIORITY = "priority"

    @property
    def cost(self) -> int:
        """Turns needed to enter a zone of this type.

        Returns:
            2 for restricted zones, 1 otherwise.
        """
        return 2 if self is ZoneType.RESTRICTED else 1

    @property
    def is_blocked(self) -> bool:
        """Whether drones may never enter this zone."""
        return self is ZoneType.BLOCKED


class ZoneRole(Enum):
    """Role of a zone in the map: start, end or plain hub."""

    START = "start_hub"
    END = "end_hub"
    HUB = "hub"


@dataclass(frozen=True)
class Zone:
    """One zone of the map with its position and metadata."""

    name: str
    x: int
    y: int
    zone_type: ZoneType
    role: ZoneRole
    max_drones: int
    color: str | None
    line: int

    @property
    def is_unlimited(self) -> bool:
        """Whether the zone has no capacity limit.

        Returns:
            True for the start and end hub, False for normal hubs.
        """
        return self.role is not ZoneRole.HUB


@dataclass(frozen=True)
class Connection:
    """Undirected connection between two zones."""

    zone_a: str
    zone_b: str
    max_link_capacity: int
    line: int

    @property
    def key(self) -> frozenset[str]:
        """Direction-independent key of the connection.

        Returns:
            The two zone names as a frozenset, so a-b equals b-a.
        """
        return frozenset((self.zone_a, self.zone_b))

    @property
    def name(self) -> str:
        """Name of the connection as written in the map."""
        return f"{self.zone_a}-{self.zone_b}"


@dataclass(frozen=True)
class DroneMap:
    """Complete parsed map: drones, hubs, zones, connections."""

    nb_drones: int
    start: Zone
    end: Zone
    zones: dict[str, Zone]
    connections: tuple[Connection, ...]
