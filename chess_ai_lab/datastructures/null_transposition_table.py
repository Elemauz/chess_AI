"""Null Object: misma interfaz que TranspositionTable pero siempre "vacia".

Permite que AlphaBetaSearch llame siempre a self.tt.probe(...)/self.tt.store(...) sin
condicionales de configuracion dentro del algoritmo; el toggle "usar TT" se resuelve
en application/search_strategy_builder.py eligiendo que implementacion inyectar.
"""

from chess_ai_lab.datastructures.tt_entry import TTEntry, TTFlag
from chess_ai_lab.datastructures.transposition_table import TranspositionTableInterface


class NullTranspositionTable(TranspositionTableInterface):
    def probe(self, key: int, depth: int, alpha: float, beta: float) -> TTEntry | None:
        return None

    def get(self, key: int) -> TTEntry | None:
        return None

    def store(self, key: int, value: float, depth: int, flag: TTFlag, best_move=None) -> None:
        return None

    def __len__(self) -> int:
        return 0
