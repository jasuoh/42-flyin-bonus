"""Mapping of map coordinates to screen positions."""

import math

from pygame import Rect, Vector2

from fly_in.models import DroneMap


class MapLayout:
    """Fits the map into a screen area."""

    PER_RING = 8

    def __init__(self, drone_map: DroneMap, area: Rect, ring: float) -> None:
        """Scale and center the zone coordinates.

        Args:
            drone_map: The parsed map.
            area: Screen area to fill.
            ring: Largest radius of the first drone ring in a zone.
        """
        zones = drone_map.zones.values()
        low_x = min(zone.x for zone in zones)
        low_y = min(zone.y for zone in zones)
        span_x = max(zone.x for zone in zones) - low_x or 1
        span_y = max(zone.y for zone in zones) - low_y or 1
        scale = min(area.width / span_x, area.height / span_y)
        offset = Vector2(
            area.left + (area.width - span_x * scale) / 2,
            area.top + (area.height - span_y * scale) / 2,
        )
        self.points = {
            zone.name: offset + Vector2(zone.x - low_x, zone.y - low_y) * scale
            for zone in zones
        }
        self.room = self._rooms(max(area.width, area.height))
        self.spacing = min(self.room.values())
        self.ring = min(ring, self.spacing * 0.35)

    def _rooms(self, fallback: float) -> dict[str, float]:
        """Measure the free space around every zone.

        Args:
            fallback: Room of a zone without neighbours.

        Returns:
            Distance to the nearest other zone, per zone name.
        """
        return {
            name: min((point.distance_to(other)
                       for other_name, other in self.points.items()
                       if other_name != name), default=fallback)
            for name, point in self.points.items()
        }

    def point(self, name: str) -> Vector2:
        """Return the screen position of a zone.

        Args:
            name: Zone name.

        Returns:
            The zone center.
        """
        return self.points[name]

    def midpoint(self, zone_a: str, zone_b: str) -> Vector2:
        """Return the middle of a connection.

        Args:
            zone_a: One end.
            zone_b: The other end.

        Returns:
            The point halfway between both zones.
        """
        return self.points[zone_a].lerp(self.points[zone_b], 0.5)

    def spot(self, name: str, slot: int, count: int) -> Vector2:
        """Return the place of one drone among several in a zone.

        Drones in the same zone are spread on rings around its center.

        Args:
            name: Zone name.
            slot: Index of the drone in the zone.
            count: Number of drones in the zone.

        Returns:
            The screen position of the drone.
        """
        if count <= 1 or slot >= 2 * self.PER_RING:
            return Vector2(self.points[name])
        ring = slot // self.PER_RING
        angle = 2 * math.pi * slot / min(count, self.PER_RING)
        radius = self.ring * (ring + 1)
        return self.points[name] + Vector2(math.cos(angle),
                                           math.sin(angle)) * radius
