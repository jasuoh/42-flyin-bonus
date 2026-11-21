"""Exceptions raised by the parser and the planner."""


class FlyInError(Exception):
    """Base class of every error the program reports."""


class MapParseError(FlyInError):
    """The map file breaks a syntax or validation rule."""

    def __init__(self, reason: str, line: int | None = None) -> None:
        """Build the error message.

        Args:
            reason: What is wrong.
            line: Line number in the map file, if known.
        """
        self.line: int | None = line
        self.reason: str = reason
        prefix = f"line {line}: " if line is not None else ""
        super().__init__(f"{prefix}{reason}")


class UnsolvableMapError(FlyInError):
    """The map is valid but no drone can reach the end."""
