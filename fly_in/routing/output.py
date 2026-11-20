from fly_in.routing.move import Move


class TurnPrinter:
    def lines(self, moves: list[Move]) -> list[str]:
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
        return [
            " ".join(token for _, token in sorted(turns[turn]))
            for turn in sorted(turns)
        ]
