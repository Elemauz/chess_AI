"""BoardLike: contrato ESTRUCTURAL (Protocol, sin coste en runtime) que documenta
exactamente que atributos/metodos de un "board" usan RulesEngine, GameState,
ZobristHasher y los algoritmos de busqueda.

Es el punto de acoplamiento que permite que `domain.board.Board` (la implementacion
Python de referencia) y `algorithms.native.native_board_adapter.NativeBoardAdapter`
(el wrapper del motor C++) sean intercambiables para quien busca una jugada, sin que
RulesEngine/GameState/ZobristHasher/MinimaxSearch/AlphaBetaSearch necesiten importar
ni conocer cual de las dos implementaciones estan usando: solo llaman metodos de
"un board". `Board` ya cumple este contrato tal cual esta (Protocol es estructural,
no requiere herencia explicita).

`CastlingRights` y `UndoInfo` se REUTILIZAN de domain.board (son value objects planos,
sin dependencia de la representacion interna del tablero) para que ZobristHasher --que
si inspecciona sus campos-- funcione identico sin importar que implementacion de
BoardLike los produjo.
"""

from typing import Protocol, runtime_checkable

from chess_ai_lab.domain.board import CastlingRights, UndoInfo
from chess_ai_lab.domain.enums import Color
from chess_ai_lab.domain.move import Move
from chess_ai_lab.domain.piece import Piece


@runtime_checkable
class BoardLike(Protocol):
    squares: list[Piece | None]
    side_to_move: Color
    castling_rights: CastlingRights
    en_passant_square: int | None
    halfmove_clock: int
    fullmove_number: int

    def generate_pseudo_legal_moves(self, color: Color) -> list[Move]: ...

    def make_move(self, move: Move) -> UndoInfo: ...

    def unmake_move(self, undo: UndoInfo) -> None: ...

    def is_in_check(self, color: Color) -> bool: ...

    def repetition_count(self) -> int: ...
