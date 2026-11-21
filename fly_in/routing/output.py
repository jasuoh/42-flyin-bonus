"""Turn-by-turn text output of a plan."""

from fly_in.routing.move import Move


class TurnPrinter:
    """Turns a list of moves into the subject's output."""

    def tokens(self, moves: list[Move]) -> dict[int, list[str]]:
        """Group the output tokens by turn.

        A move into a restricted zone gives 'D<id>-<from>-<to>' on its
        departure turn and 'D<id>-<to>' on its arrival turn. Any other move
        gives only 'D<id>-<to>'.

        Args:
            moves: All moves of the plan.

        Returns:
            Tokens per turn, sorted by drone id, turns in order.
        """
        turns: dict[int, list[tuple[int, str]]] = {}
        for move in moves:
            if move.is_flight:
                token = f"D{move.drone}-{move.origin}-{move.target}"
                turns.setdefault(move.departure, []).append(
                    (move.drone, token)
                )
            turns.setdefault(move.arrival, []).append(
                (move.drone, f"D{move.drone}-{move.target}")
            )
        return {
            turn: [token for _, token in sorted(turns[turn])]
            for turn in sorted(turns)
        }

    def lines(self, moves: list[Move]) -> list[str]:
        """Build the output lines.

        Args:
            moves: All moves of the plan.

        Returns:
            One space-separated line per turn.
        """
        return [" ".join(tokens) for tokens in self.tokens(moves).values()]
