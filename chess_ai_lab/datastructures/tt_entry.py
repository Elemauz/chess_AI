"""Entrada de la Tabla de Transposicion."""

from dataclasses import dataclass
from enum import Enum, auto

from chess_ai_lab.domain.move import Move


class TTFlag(Enum):
    EXACT = auto()        # valor exacto (nodo PV)
    LOWER_BOUND = auto()  # corte beta: el valor real es >= entry.value
    UPPER_BOUND = auto()  # corte alfa: el valor real es <= entry.value


@dataclass(frozen=True, slots=True)
class TTEntry:
    key: int
    value: float
    depth: int
    flag: TTFlag
    best_move: Move | None
