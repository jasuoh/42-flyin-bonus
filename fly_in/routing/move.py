"""The Move record produced by the planner."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Move:
    """One drone going from one zone to the next."""

    drone: int
    origin: str
    target: str
    departure: int
    arrival: int

    @property
    def is_flight(self) -> bool:
        """Whether the move spends a turn on the connection.

        Returns:
            True for moves into a restricted zone.
        """
        return self.arrival > self.departure
