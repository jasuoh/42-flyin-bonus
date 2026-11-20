from fly_in.routing.move import Move


class TurnPrinter:
    def tokens(self, moves: list[Move]) -> dict[int, list[str]]:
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
        return [" ".join(tokens) for tokens in self.tokens(moves).values()]
