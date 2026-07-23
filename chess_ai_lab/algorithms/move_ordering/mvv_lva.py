"""MVV-LVA: Most Valuable Victim - Least Valuable Attacker.

Ordena las capturas primero, priorizando capturar la pieza mas valiosa con el
atacante menos valioso (heuristica clasica para maximizar cortes tempranos en
Alpha-Beta). Los movimientos que no son captura quedan al final, en su orden
original relativo.
"""

from chess_ai_lab.algorithms.move_ordering.move_ordering_strategy import MoveOrderingStrategy
from chess_ai_lab.domain.enums import PIECE_VALUES
from chess_ai_lab.domain.game_state import GameState
from chess_ai_lab.domain.move import Move


CAPTURE_BAND = 1_000_000  # banda de magnitud: siempre por encima de killers/historial


class MvvLvaOrdering(MoveOrderingStrategy):
    name = "mvv_lva"

    def score(self, move: Move, state: GameState, depth: int) -> float:
        if not move.is_capture or move.captured_piece is None:
            return 0.0
        victim_value = PIECE_VALUES[move.captured_piece.piece_type]
        attacker_value = PIECE_VALUES[move.piece.piece_type]
        return CAPTURE_BAND + victim_value * 10 - attacker_value
