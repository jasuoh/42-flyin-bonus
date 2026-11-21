"""Parser that turns a map file into a DroneMap."""

import re
from collections.abc import Callable

from fly_in.errors import MapParseError
from fly_in.models import Connection, DroneMap, Zone, ZoneRole, ZoneType
from fly_in.parsing.metadata import MetadataParser
from fly_in.parsing.source import SourceLine, SourceReader


class MapParser:
    """Validating parser for the Fly-In map format."""

    ZONE_KEYS: tuple[str, ...] = ("zone", "color", "max_drones")
    CONNECTION_KEYS: tuple[str, ...] = ("max_link_capacity",)
    POSITIVE_INT = re.compile(r"[0-9]+")
    INT = re.compile(r"-?[0-9]+")

    def __init__(self) -> None:
        """Set up the line handlers and an empty state."""
        self._reader = SourceReader()
        self._metadata = MetadataParser()
        self._handlers: dict[str, Callable[[str], None]] = {
            "nb_drones": self._parse_nb_drones,
            "start_hub": self._parse_start_hub,
            "end_hub": self._parse_end_hub,
            "hub": self._parse_hub,
            "connection": self._parse_connection,
        }
        self._reset()

    def _reset(self) -> None:
        """Forget everything parsed so far."""
        self._line: int = 0
        self._nb_drones: int | None = None
        self._nb_drones_line: int = 0
        self._start: Zone | None = None
        self._end: Zone | None = None
        self._zones: dict[str, Zone] = {}
        self._connections: dict[frozenset[str], Connection] = {}

    def parse_file(self, path: str) -> DroneMap:
        """Parse a map file.

        Args:
            path: Path of the map file.

        Returns:
            The parsed map.

        Raises:
            FlyInError: If the file cannot be read or is invalid.
        """
        return self.parse_lines(self._reader.read(path))

    def parse_text(self, text: str) -> DroneMap:
        """Parse map text that is already in memory.

        Args:
            text: Content of a map file.

        Returns:
            The parsed map.
        """
        return self.parse_lines(self._reader.split(text))

    def parse_lines(self, lines: list[SourceLine]) -> DroneMap:
        """Parse a list of meaningful lines.

        Args:
            lines: Lines from SourceReader.

        Returns:
            The parsed map.

        Raises:
            MapParseError: On the first invalid line.
        """
        self._reset()
        if not lines:
            raise MapParseError("the map is empty")
        for line in lines:
            self._line = line.number
            self._parse_line(line.text)
        return self._build()

    def _fail(self, reason: str) -> MapParseError:
        """Build a parse error for the current line.

        Args:
            reason: What is wrong.

        Returns:
            The error, ready to be raised.
        """
        return MapParseError(reason, self._line)

    def _parse_line(self, text: str) -> None:
        """Dispatch one line to the handler of its key.

        Args:
            text: The line without comments.
        """
        key, colon, value = text.partition(":")
        key = key.strip()
        if not colon:
            raise self._fail(f"expected '<key>: <value>', got '{text}'")
        if key not in self._handlers:
            raise self._fail(
                f"unknown key '{key}' "
                f"(allowed: {', '.join(self._handlers)})"
            )
        if self._nb_drones is None and key != "nb_drones":
            raise self._fail("the first line must define nb_drones")
        self._handlers[key](value.strip())

    # ------------------------------------------------------------------ #
    # Handlers, one per key
    # ------------------------------------------------------------------ #

    def _parse_nb_drones(self, value: str) -> None:
        """Handle 'nb_drones: <n>'.

        Args:
            value: Text after the colon.
        """
        if self._nb_drones is not None:
            raise self._fail(
                "nb_drones is defined twice "
                f"(first on line {self._nb_drones_line})"
            )
        self._nb_drones = self._positive_int(value, "nb_drones")
        self._nb_drones_line = self._line

    def _parse_start_hub(self, value: str) -> None:
        """Handle the 'start_hub:' line.

        Args:
            value: Text after the colon.
        """
        if self._start is not None:
            raise self._fail(
                f"start_hub is defined twice (first on line "
                f"{self._start.line})"
            )
        self._start = self._parse_zone(value, ZoneRole.START)

    def _parse_end_hub(self, value: str) -> None:
        """Handle the 'end_hub:' line.

        Args:
            value: Text after the colon.
        """
        if self._end is not None:
            raise self._fail(
                f"end_hub is defined twice (first on line "
                f"{self._end.line})"
            )
        self._end = self._parse_zone(value, ZoneRole.END)

    def _parse_hub(self, value: str) -> None:
        """Handle a 'hub:' line.

        Args:
            value: Text after the colon.
        """
        self._parse_zone(value, ZoneRole.HUB)

    def _parse_connection(self, value: str) -> None:
        """Handle a 'connection: a-b [...]' line.

        Args:
            value: Text after the colon.
        """
        fields, metadata = self._split(value, self.CONNECTION_KEYS)
        if len(fields) != 1:
            raise self._fail(self._field_count_reason(
                fields, 1, "<zone1>-<zone2> [metadata]"
            ))
        names = fields[0].split("-")
        if len(names) != 2 or not all(names):
            raise self._fail(
                f"invalid connection '{fields[0]}': expected "
                "<zone1>-<zone2> (zone names cannot contain dashes)"
            )
        zone_a, zone_b = names
        if zone_a == zone_b:
            raise self._fail(f"zone '{zone_a}' is connected to itself")
        for name in names:
            if name not in self._zones:
                raise self._fail(
                    f"unknown zone '{name}' (a connection may only use "
                    "zones defined on an earlier line)"
                )
        capacity = self._positive_int(
            metadata.get("max_link_capacity", "1"), "max_link_capacity"
        )
        connection = Connection(zone_a, zone_b, capacity, self._line)
        if connection.key in self._connections:
            first = self._connections[connection.key]
            raise self._fail(
                f"connection '{connection.name}' is defined twice "
                f"(first as '{first.name}' on line {first.line})"
            )
        self._connections[connection.key] = connection

    # ------------------------------------------------------------------ #
    # Helpers
    # ------------------------------------------------------------------ #

    def _parse_zone(self, value: str, role: ZoneRole) -> Zone:
        """Parse and register a zone of any role.

        Args:
            value: Text after the colon: '<name> <x> <y> [metadata]'.
            role: Role of the zone.

        Returns:
            The new zone.
        """
        fields, metadata = self._split(value, self.ZONE_KEYS)
        if len(fields) != 3:
            raise self._fail(self._field_count_reason(
                fields, 3, "<name> <x> <y> [metadata]"
            ))
        name, x, y = fields
        if "-" in name:
            raise self._fail(
                f"invalid zone name '{name}': dashes are not allowed"
            )
        if name in self._zones:
            raise self._fail(
                f"zone '{name}' is defined twice "
                f"(first on line {self._zones[name].line})"
            )
        zone = Zone(
            name=name,
            x=self._int(x, "x coordinate"),
            y=self._int(y, "y coordinate"),
            zone_type=self._zone_type(metadata.get("zone", "normal")),
            role=role,
            max_drones=self._max_drones(metadata, role),
            color=metadata.get("color"),
            line=self._line,
        )
        if zone.is_unlimited and zone.zone_type.is_blocked:
            raise self._fail(f"the {role.value} '{name}' cannot be blocked")
        self._zones[name] = zone
        return zone

    def _max_drones(self, metadata: dict[str, str], role: ZoneRole) -> int:
        """Read the max_drones value of a zone.

        The subject says max_drones is ignored on the start and end hub,
        so it is only validated on normal hubs.

        Args:
            metadata: Metadata of the zone.
            role: Role of the zone.

        Returns:
            The capacity of the zone (1 if not given or ignored).
        """
        if role is not ZoneRole.HUB:
            return 1
        return self._positive_int(
            metadata.get("max_drones", "1"), "max_drones"
        )

    def _split(
        self, value: str, allowed: tuple[str, ...]
    ) -> tuple[list[str], dict[str, str]]:
        """Split fields and metadata, as a parse error on failure.

        Args:
            value: Text after the colon.
            allowed: Allowed metadata keys.

        Returns:
            The fields and the metadata dict.
        """
        try:
            return self._metadata.split(value, allowed)
        except ValueError as error:
            raise self._fail(str(error))

    def _field_count_reason(
        self, fields: list[str], expected: int, syntax: str
    ) -> str:
        """Explain a wrong number of fields.

        Args:
            fields: The fields found.
            expected: How many fields were expected.
            syntax: The expected syntax, for the message.

        Returns:
            The error reason.
        """
        if len(fields) > expected:
            extra = " ".join(fields[expected:])
            return (
                f"unexpected '{extra}': expected {syntax} "
                "(metadata must be inside [...])"
            )
        return f"missing fields: expected {syntax}"

    def _zone_type(self, text: str) -> ZoneType:
        """Convert a zone type name.

        Args:
            text: Value of the 'zone=' metadata.

        Returns:
            The matching ZoneType.
        """
        try:
            return ZoneType(text)
        except ValueError:
            allowed = ", ".join(zone_type.value for zone_type in ZoneType)
            raise self._fail(
                f"invalid zone type '{text}' (allowed: {allowed})"
            )

    def _int(self, text: str, what: str) -> int:
        """Parse an integer, as a parse error on failure.

        Args:
            text: The text to parse.
            what: What the value is, for the message.

        Returns:
            The integer.
        """
        if not self.INT.fullmatch(text):
            raise self._fail(f"{what} must be an integer, got '{text}'")
        return int(text)

    def _positive_int(self, text: str, what: str) -> int:
        """Parse an integer greater than zero.

        Args:
            text: The text to parse.
            what: What the value is, for the message.

        Returns:
            The integer.
        """
        if not self.POSITIVE_INT.fullmatch(text) or int(text) == 0:
            raise self._fail(
                f"{what} must be a positive integer, got '{text}'"
            )
        return int(text)

    def _build(self) -> DroneMap:
        """Check that the map is complete and build it.

        Returns:
            The finished map.

        Raises:
            MapParseError: If nb_drones, start_hub or end_hub is missing.
        """
        if self._nb_drones is None:
            raise MapParseError("missing nb_drones")
        if self._start is None:
            raise MapParseError("missing start_hub")
        if self._end is None:
            raise MapParseError("missing end_hub")
        return DroneMap(
            nb_drones=self._nb_drones,
            start=self._start,
            end=self._end,
            zones=dict(self._zones),
            connections=tuple(self._connections.values()),
        )
