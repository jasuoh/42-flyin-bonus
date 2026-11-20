from dataclasses import dataclass


@dataclass(frozen=True)
class Move:
    drone: int
    origin: str
    target: str
    departure: int
    arrival: int

    @property
    def is_flight(self) -> bool:
        return self.arrival > self.departure
