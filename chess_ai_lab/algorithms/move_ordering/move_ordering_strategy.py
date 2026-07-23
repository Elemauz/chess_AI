"""Contrato Strategy para el ordenamiento de movimientos antes de explorarlos.

Cada estrategia concreta implementa `score`: un numero mayor significa "probar antes".
Las estrategias se disenan en BANDAS de magnitud bien separadas (ver mvv_lva.py,
killer_moves.py, history_heuristic.py) para que, al sumarlas en CompositeMoveOrdering,
el orden resultante respete la jerarquia clasica capturas > killer moves > historial
sin que una banda pueda "invadir" a otra.

`record_cutoff` es el gancho que usan Killer Moves e History Heuristic para
aprender de los cortes beta que va produciendo la propia busqueda; las estrategias
que no necesitan aprender (MVV-LVA, Null) simplemente no lo sobreescriben.
"""

from abc import ABC, abstractmethod

from chess_ai_lab.domain.game_state import GameState
from chess_ai_lab.domain.move import Move


class MoveOrderingStrategy(ABC):
    name: str = "move_ordering"

    @abstractmethod
    def score(self, move: Move, state: GameState, depth: int) -> float: ...

    def order_moves(self, moves: list[Move], state: GameState, depth: int) -> list[Move]:
        return sorted(moves, key=lambda m: self.score(m, state, depth), reverse=True)

    def record_cutoff(self, move: Move, depth: int, state: GameState) -> None:
        """Se llama cuando `move` produjo un corte beta a la profundidad `depth`."""
        return None
