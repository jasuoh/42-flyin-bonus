"""Reading map files into numbered, comment-free lines."""

from dataclasses import dataclass

from fly_in.errors import FlyInError, MapParseError


@dataclass(frozen=True)
class SourceLine:
    """One meaningful line of the map with its line number."""

    number: int
    text: str


class SourceReader:
    """Reads a map file and strips comments and blanks."""

    COMMENT = "#"

    def read(self, path: str) -> list[SourceLine]:
        """Read a map file from disk.

        Args:
            path: Path of the map file.

        Returns:
            The meaningful lines of the file.

        Raises:
            MapParseError: If the file is not valid UTF-8.
            FlyInError: If the file cannot be opened.
        """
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
        """Split map text into meaningful lines.

        Everything after '#' is a comment. Empty lines are dropped, line
        numbers are kept for error messages.

        Args:
            text: Content of a map file.

        Returns:
            The remaining lines with their original line numbers.
        """
        lines: list[SourceLine] = []
        for number, raw in enumerate(text.split("\n"), start=1):
            content = raw.split(self.COMMENT, 1)[0].strip()
            if content:
                lines.append(SourceLine(number, content))
        return lines
