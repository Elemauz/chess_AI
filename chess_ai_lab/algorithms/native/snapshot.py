"""Conversion en la frontera Python <-> motor nativo.

Todas las funciones son deliberadamente pequeñas y sin estado: son la UNICA parte
del proyecto que sabe que los enums de `chess_engine_native` comparten los mismos
valores enteros que `chess_ai_lab.domain.enums` (Color, PieceType, MoveType), lo que
permite convertir con una simple llamada al constructor del enum en vez de tablas de
traduccion. Si esa invariante numerica se rompiera algun dia, este es el unico
archivo que habria que tocar.
"""

from chess_ai_lab.domain.board import CastlingRights, UndoInfo
from chess_ai_lab.domain.enums import Color, MoveType, PieceType
from chess_ai_lab.domain.move import Move
from chess_ai_lab.domain.piece import Piece


def piece_to_code(piece: Piece | None) -> int:
    if piece is None:
        return 0
    code = piece.piece_type.value
    return code if piece.color is Color.WHITE else -code


def code_to_piece(code: int) -> Piece | None:
    if code == 0:
        return None
    color = Color.WHITE if code > 0 else Color.BLACK
    return Piece(color, PieceType(abs(code)))


def squares_to_codes(squares: list[Piece | None]) -> list[int]:
    return [piece_to_code(p) for p in squares]


def codes_to_squares(codes) -> list[Piece | None]:
    return [code_to_piece(int(c)) for c in codes]


def to_native_color(color: Color, native_module) -> object:
    return native_module.Color(color.value)


def from_native_color(native_color) -> Color:
    return Color(int(native_color))


def to_native_castling(rights: CastlingRights, native_module):
    return native_module.CastlingRights(
        rights.white_kingside, rights.white_queenside, rights.black_kingside, rights.black_queenside
    )


def from_native_castling(native_rights) -> CastlingRights:
    return CastlingRights(
        white_kingside=native_rights.white_kingside,
        white_queenside=native_rights.white_queenside,
        black_kingside=native_rights.black_kingside,
        black_queenside=native_rights.black_queenside,
    )


def board_to_native(board, native_module):
    """Construye un `native_module.Board` con la MISMA posicion que `board`
    (cualquier BoardLike: Board de Python o incluso otro NativeBoardAdapter)."""
    return native_module.Board(
        squares_to_codes(board.squares),
        to_native_color(board.side_to_move, native_module),
        to_native_castling(board.castling_rights, native_module),
        board.en_passant_square if board.en_passant_square is not None else -1,
        board.halfmove_clock,
        board.fullmove_number,
    )


def native_move_to_move(native_move) -> Move:
    return Move(
        from_square=native_move.from_square,
        to_square=native_move.to_square,
        piece=Piece(from_native_color(native_move.piece_color), PieceType(int(native_move.piece_type))),
        move_type=MoveType(int(native_move.move_type)),
        captured_piece=(
            Piece(from_native_color(native_move.captured_color), PieceType(int(native_move.captured_type)))
            if native_move.has_capture
            else None
        ),
        promotion_type=PieceType(int(native_move.promotion_type)) if native_move.has_promotion else None,
        en_passant_target=native_move.en_passant_target if native_move.en_passant_target >= 0 else None,
    )


def native_undo_to_undo(native_undo) -> UndoInfo:
    return UndoInfo(
        move=native_move_to_move(native_undo.move),
        captured_piece=(
            Piece(from_native_color(native_undo.captured_color), PieceType(int(native_undo.captured_type)))
            if native_undo.has_capture
            else None
        ),
        captured_square=native_undo.captured_square if native_undo.captured_square >= 0 else None,
        prev_castling_rights=from_native_castling(native_undo.prev_castling_rights),
        prev_en_passant_square=(
            native_undo.prev_en_passant_square if native_undo.prev_en_passant_square >= 0 else None
        ),
        prev_halfmove_clock=native_undo.prev_halfmove_clock,
        rook_from=native_undo.rook_from if native_undo.rook_from >= 0 else None,
        rook_to=native_undo.rook_to if native_undo.rook_to >= 0 else None,
    )
