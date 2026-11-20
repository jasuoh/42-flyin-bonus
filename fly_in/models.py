from dataclasses import dataclass
from enum import Enum


class ZoneType(Enum):
    NORMAL = "normal"
    BLOCKED = "blocked"
    RESTRICTED = "restricted"
    PRIORITY = "priority"

    @property
    def cost(self) -> int:
        return 2 if self is ZoneType.RESTRICTED else 1

    @property
    def is_blocked(self) -> bool:
        return self is ZoneType.BLOCKED


class ZoneRole(Enum):
    START = "start_hub"
    END = "end_hub"
    HUB = "hub"


@dataclass(frozen=True)
class Zone:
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
        return self.role is not ZoneRole.HUB


@dataclass(frozen=True)
class Connection:
    zone_a: str
    zone_b: str
    max_link_capacity: int
    line: int

    @property
    def key(self) -> frozenset[str]:
        return frozenset((self.zone_a, self.zone_b))

    @property
    def name(self) -> str:
        return f"{self.zone_a}-{self.zone_b}"


@dataclass(frozen=True)
class DroneMap:
    nb_drones: int
    start: Zone
    end: Zone
    zones: dict[str, Zone]
    connections: tuple[Connection, ...]
