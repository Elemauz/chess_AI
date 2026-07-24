"""HybridSearchStrategy: Decorator que ejecuta un SearchStrategy Python (Minimax o
AlphaBeta, SIN MODIFICAR) contra una copia "sombra" de la posicion respaldada por
NativeBoardAdapter, en vez de contra el `domain.board.Board` puro.

Es la pieza que materializa el modo Hibrido: la recursion, la evaluacion, el move
ordering, la Tabla de Transposicion y TODA la instrumentacion siguen siendo
exactamente el mismo codigo Python que en modo PYTHON -- lo unico que cambia es que
`state.board` (mecanica del tablero: make/unmake/movegen/jaque) esta respaldado por
C++. La GameSession real nunca se toca: se construye una GameState nueva y
descartable solo para la duracion de esta busqueda.
"""

from chess_ai_lab.algorithms.native.native_board_adapter import NativeBoardAdapter
from chess_ai_lab.algorithms.search_result import SearchResult
from chess_ai_lab.algorithms.search_strategy import SearchStrategy
from chess_ai_lab.domain.game_state import GameState
from chess_ai_lab.domain.rules_engine import RulesEngine


class HybridSearchStrategy(SearchStrategy):
    def __init__(self, wrapped: SearchStrategy, native_module) -> None:
        self._wrapped = wrapped
        self._native_module = native_module
        self.name = f"hybrid[{getattr(wrapped, 'name', 'search')}]"

    @property
    def wrapped(self) -> SearchStrategy:
        return self._wrapped

    def find_best_move(self, state: GameState, depth: int) -> SearchResult:
        shadow_board = NativeBoardAdapter.from_board_like(state.board, self._native_module)
        shadow_state = GameState(board=shadow_board, rules=RulesEngine())
        return self._wrapped.find_best_move(shadow_state, depth)
