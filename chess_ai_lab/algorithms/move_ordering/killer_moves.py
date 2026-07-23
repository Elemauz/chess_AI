"""Killer Moves: recuerda, por profundidad, los movimientos que NO son captura y que
produjeron un corte beta -- suelen ser buenos en otras ramas de la misma profundidad
aunque cambie la posicion exacta.

Se guardan como maximo `slots_per_depth` por nivel (tipicamente 2), en un esquema FIFO.
"""

from collections import defaultdict, deque

from chess_ai_lab.algorithms.move_ordering.move_ordering_strategy import MoveOrderingStrategy
from chess_ai_lab.domain.game_state import GameState
from chess_ai_lab.domain.move import Move


KILLER_BAND = 500_000  # por debajo de CAPTURE_BAND, por encima de HISTORY_BAND


class KillerMovesOrdering(MoveOrderingStrategy):
    name = "killer_moves"

    def __init__(self, slots_per_depth: int = 2) -> None:
        self._slots_per_depth = slots_per_depth
        self._killers: dict[int, deque] = defaultdict(lambda: deque(maxlen=slots_per_depth))

    def score(self, move: Move, state: GameState, depth: int) -> float:
        if move.is_capture:
            return 0.0
        for priority, killer in enumerate(self._killers.get(depth, ())):
            if killer == move:
                return KILLER_BAND - priority  # mas reciente (indice 0) puntua mas alto
        return 0.0

    def record_cutoff(self, move: Move, depth: int, state: GameState) -> None:
        if move.is_capture:
            return  # MVV-LVA ya prioriza capturas; killers son para jugadas silenciosas
        bucket = self._killers[depth]
        if move in bucket:
            return
        bucket.appendleft(move)
