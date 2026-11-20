from dataclasses import dataclass

from fly_in.errors import FlyInError, MapParseError


@dataclass(frozen=True)
class SourceLine:
    number: int
    text: str


class SourceReader:
    COMMENT = "#"

    def read(self, path: str) -> list[SourceLine]:
        try:
            with open(path, encoding="utf-8-sig") as file:
                text = file.read()
        except UnicodeDecodeError:
            raise MapParseError("the map file is not valid UTF-8 text")
        except OSError as error:
            raise FlyInError(
                f"cannot read map file '{path}': {error.strerror}"
            )
        return self.split(text)

    def split(self, text: str) -> list[SourceLine]:
        lines: list[SourceLine] = []
        for number, raw in enumerate(text.split("\n"), start=1):
            content = raw.split(self.COMMENT, 1)[0].strip()
            if content:
                lines.append(SourceLine(number, content))
        return lines
