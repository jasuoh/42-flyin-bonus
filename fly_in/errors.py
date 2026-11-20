class FlyInError(Exception):
    pass


class MapParseError(FlyInError):
    def __init__(self, reason: str, line: int | None = None) -> None:
        self.line: int | None = line
        self.reason: str = reason
        prefix = f"line {line}: " if line is not None else ""
        super().__init__(f"{prefix}{reason}")


class UnsolvableMapError(FlyInError):
    pass
