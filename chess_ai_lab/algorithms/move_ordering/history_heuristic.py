"""History Heuristic: acumula, por (color, origen, destino), un puntaje que crece
cada vez que ese movimiento produce un corte beta, ponderado por profundidad^2
(las jugadas que cortan cerca de la raiz son mas valiosas). Se usa para ordenar
los movimientos silenciosos que no son ni captura ni killer move.
"""

from collections import defaultdict

from chess_ai_lab.algorithms.move_ordering.move_ordering_strategy import MoveOrderingStrategy
from chess_ai_lab.domain.enums import Color
from chess_ai_lab.domain.game_state import GameState
from chess_ai_lab.domain.move import Move


HISTORY_BAND_CAP = 100_000  # tope: nunca debe alcanzar KILLER_BAND (500_000)


class HistoryHeuristicOrdering(MoveOrderingStrategy):
    name = "history_heuristic"

    def __init__(self) -> None:
        self._scores: dict[tuple[Color, int, int], int] = defaultdict(int)

    def _key(self, color: Color, move: Move) -> tuple[Color, int, int]:
        return (color, move.from_square, move.to_square)

    def score(self, move: Move, state: GameState, depth: int) -> float:
        if move.is_capture:
            return 0.0
        raw = self._scores.get(self._key(state.side_to_move, move), 0)
        return min(raw, HISTORY_BAND_CAP)

    def record_cutoff(self, move: Move, depth: int, state: GameState) -> None:
        if move.is_capture:
            return
        self._scores[self._key(state.side_to_move, move)] += depth * depth
