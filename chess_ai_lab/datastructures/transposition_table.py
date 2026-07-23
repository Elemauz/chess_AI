"""Tabla de Transposicion: cache hash (clave Zobrist -> TTEntry), O(1) amortizado.

Complementa al arbol AVL: aqui se resuelve "ya evalue esta posicion exacta?" (lookup
puntual), mientras que el AVL resuelve consultas ORDENADAS sobre el conjunto de
posiciones evaluadas (ranking, rango). No se mezclan responsabilidades.

Expone `on_operation` (Observer) para que la capa de instrumentacion cuente TT
hits/misses/stores sin que esta clase conozca al EventBus.
"""

from abc import ABC, abstractmethod
from collections.abc import Callable

from chess_ai_lab.datastructures.tt_entry import TTEntry, TTFlag

OperationCallback = Callable[[str, int], None]  # (op: "hit"|"miss"|"store", key)


class TranspositionTableInterface(ABC):
    @abstractmethod
    def probe(self, key: int, depth: int, alpha: float, beta: float) -> TTEntry | None: ...

    @abstractmethod
    def get(self, key: int) -> TTEntry | None: ...

    @abstractmethod
    def store(self, key: int, value: float, depth: int, flag: TTFlag, best_move=None) -> None: ...

    @abstractmethod
    def __len__(self) -> int: ...


class TranspositionTable(TranspositionTableInterface):
    def __init__(self, max_entries: int = 1_000_000, on_operation: OperationCallback | None = None) -> None:
        self._table: dict[int, TTEntry] = {}
        self._max_entries = max_entries
        self._on_operation = on_operation

    def __len__(self) -> int:
        return len(self._table)

    def get(self, key: int) -> TTEntry | None:
        return self._table.get(key)

    def probe(self, key: int, depth: int, alpha: float, beta: float) -> TTEntry | None:
        entry = self._table.get(key)
        if entry is None or entry.depth < depth:
            self._report("miss", key)
            return None
        if entry.flag is TTFlag.EXACT:
            self._report("hit", key)
            return entry
        if entry.flag is TTFlag.LOWER_BOUND and entry.value >= beta:
            self._report("hit", key)
            return entry
        if entry.flag is TTFlag.UPPER_BOUND and entry.value <= alpha:
            self._report("hit", key)
            return entry
        self._report("miss", key)
        return None

    def store(self, key: int, value: float, depth: int, flag: TTFlag, best_move=None) -> None:
        existing = self._table.get(key)
        if existing is not None and existing.depth > depth:
            return  # conservar la entrada mas profunda (mas confiable)
        if existing is None and len(self._table) >= self._max_entries:
            self._table.pop(next(iter(self._table)))  # reemplazo FIFO simple
        self._table[key] = TTEntry(key, value, depth, flag, best_move)
        self._report("store", key)

    def _report(self, op: str, key: int) -> None:
        if self._on_operation is not None:
            self._on_operation(op, key)
