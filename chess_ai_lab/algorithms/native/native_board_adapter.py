"""NativeBoardAdapter: implementa BoardLike delegando la mecanica (make/unmake,
movegen, deteccion de jaque) al motor nativo C++.

Es el UNICO punto de acoplamiento del modo Hibrido: RulesEngine, GameState,
ZobristHasher y los algoritmos de busqueda (Minimax/AlphaBeta) no cambian ni una
linea -- solo llaman metodos de "un board", y aqui reciben el rendimiento de C++ en
la operacion mas cara del arbol de busqueda (generar y aplicar jugadas) sin perder
nada de instrumentacion, porque la recursion sigue siendo 100% Python.

Nota sobre `make_move`/`unmake_move`: hacia afuera devuelven/reciben un
`domain.board.UndoInfo` de verdad (necesario porque ZobristHasher.update_hash inspecciona
sus campos), pero el mecanismo real de deshacer usa un stack interno con los objetos
`UndoInfo` NATIVOS (que no se pueden reconstruir desde Python porque no se expuso un
constructor para ellos -- a proposito, solo Board.make_move nativo debe producirlos).
Esto es seguro porque make_move/unmake_move SIEMPRE se llaman de forma anidada
correctamente (LIFO), tanto por la busqueda como por RulesEngine.generate_legal_moves
al simular cada jugada pseudo-legal para filtrar legalidad.

Cachea la ultima lista de jugadas pseudo-legales nativas generadas para evitar
regenerarlas dentro de `make_move` en el patron comun
`for move in board.generate_pseudo_legal_moves(c): board.make_move(move)`. La cache
se invalida comparando tambien el hash de Zobrist de la posicion ACTUAL, no solo el
color: en una busqueda recursiva, dos nodos distintos del arbol pueden tener el mismo
color a mover (la paridad de profundidad se repite) pero ser posiciones totalmente
distintas, asi que validar solo por color produciria falsos aciertos de cache.
"""

from chess_ai_lab.algorithms.native import snapshot
from chess_ai_lab.domain.board import CastlingRights, UndoInfo
from chess_ai_lab.domain.enums import Color
from chess_ai_lab.domain.move import Move


class NativeBoardAdapter:
    def __init__(self, native_module, native_board) -> None:
        self._native_module = native_module
        self._native_board = native_board
        self._undo_stack: list = []
        self._pseudo_legal_cache_color: Color | None = None
        self._pseudo_legal_cache_hash: int | None = None
        self._pseudo_legal_cache_moves: list = []

    @classmethod
    def from_board_like(cls, board, native_module) -> "NativeBoardAdapter":
        return cls(native_module, snapshot.board_to_native(board, native_module))

    # ------------------------------------------------------------------ BoardLike
    @property
    def squares(self) -> list:
        return snapshot.codes_to_squares(self._native_board.squares)

    @property
    def side_to_move(self) -> Color:
        return snapshot.from_native_color(self._native_board.side_to_move)

    @property
    def castling_rights(self) -> CastlingRights:
        return snapshot.from_native_castling(self._native_board.castling_rights)

    @property
    def en_passant_square(self) -> int | None:
        value = self._native_board.en_passant_square
        return value if value >= 0 else None

    @property
    def halfmove_clock(self) -> int:
        return self._native_board.halfmove_clock

    @property
    def fullmove_number(self) -> int:
        return self._native_board.fullmove_number

    def generate_pseudo_legal_moves(self, color: Color) -> list[Move]:
        native_moves = self._native_board.generate_pseudo_legal_moves(
            snapshot.to_native_color(color, self._native_module)
        )
        self._pseudo_legal_cache_color = color
        self._pseudo_legal_cache_hash = self._native_board.zobrist_hash
        self._pseudo_legal_cache_moves = list(native_moves)
        return [snapshot.native_move_to_move(nm) for nm in native_moves]

    def make_move(self, move: Move) -> UndoInfo:
        native_move = self._find_native_move(move)
        native_undo = self._native_board.make_move(native_move)
        self._undo_stack.append(native_undo)
        return snapshot.native_undo_to_undo(native_undo)

    def unmake_move(self, undo: UndoInfo) -> None:
        native_undo = self._undo_stack.pop()
        self._native_board.unmake_move(native_undo)

    def is_in_check(self, color: Color) -> bool:
        return self._native_board.is_in_check(snapshot.to_native_color(color, self._native_module))

    def repetition_count(self) -> int:
        return self._native_board.repetition_count()

    # ------------------------------------------------------------------ internos
    def _find_native_move(self, move: Move):
        cache_valid = (
            self._pseudo_legal_cache_color is move.piece.color
            and self._pseudo_legal_cache_hash == self._native_board.zobrist_hash
        )
        if cache_valid:
            found = self._match_in(self._pseudo_legal_cache_moves, move)
            if found is not None:
                return found
        native_moves = self._native_board.generate_pseudo_legal_moves(
            snapshot.to_native_color(move.piece.color, self._native_module)
        )
        found = self._match_in(native_moves, move)
        if found is None:
            raise ValueError(f"No se encontro la jugada nativa equivalente a {move.uci()}")
        return found

    @staticmethod
    def _match_in(native_moves, move: Move):
        for nm in native_moves:
            if nm.from_square != move.from_square or nm.to_square != move.to_square:
                continue
            if move.promotion_type is None:
                if not nm.has_promotion:
                    return nm
            elif nm.has_promotion and int(nm.promotion_type) == move.promotion_type.value:
                return nm
        return None
