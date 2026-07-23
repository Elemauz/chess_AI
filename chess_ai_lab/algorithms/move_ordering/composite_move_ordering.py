"""Composite: combina varias MoveOrderingStrategy sumando sus `score()` por bandas.

Al estar cada sub-estrategia disenada con bandas de magnitud disjuntas (ver
mvv_lva.CAPTURE_BAND > killer_moves.KILLER_BAND > history_heuristic.HISTORY_BAND_CAP),
una sola ordenacion por la suma respeta la jerarquia capturas > killers > historial
sin necesidad de encadenar sorts independientes (que se pisarian entre si).
`record_cutoff` se reenvia a todas las sub-estrategias.
"""

from chess_ai_lab.algorithms.move_ordering.move_ordering_strategy import MoveOrderingStrategy
from chess_ai_lab.domain.game_state import GameState
from chess_ai_lab.domain.move import Move


class CompositeMoveOrdering(MoveOrderingStrategy):
    name = "composite"

    def __init__(self, strategies: list[MoveOrderingStrategy]) -> None:
        self._strategies = strategies

    def score(self, move: Move, state: GameState, depth: int) -> float:
        return sum(strategy.score(move, state, depth) for strategy in self._strategies)

    def record_cutoff(self, move: Move, depth: int, state: GameState) -> None:
        for strategy in self._strategies:
            strategy.record_cutoff(move, depth, state)
