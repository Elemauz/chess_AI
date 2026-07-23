"""Tipos enumerados compartidos por toda la capa de dominio."""

from enum import Enum, auto


class Color(Enum):
    WHITE = auto()
    BLACK = auto()

    @property
    def opposite(self) -> "Color":
        return Color.BLACK if self is Color.WHITE else Color.WHITE


class PieceType(Enum):
    PAWN = auto()
    KNIGHT = auto()
    BISHOP = auto()
    ROOK = auto()
    QUEEN = auto()
    KING = auto()


class MoveType(Enum):
    NORMAL = auto()
    CAPTURE = auto()
    DOUBLE_PAWN_PUSH = auto()
    EN_PASSANT = auto()
    CASTLE_KINGSIDE = auto()
    CASTLE_QUEENSIDE = auto()
    PROMOTION = auto()
    PROMOTION_CAPTURE = auto()


class GameResult(Enum):
    IN_PROGRESS = auto()
    WHITE_WINS = auto()
    BLACK_WINS = auto()
    DRAW_STALEMATE = auto()
    DRAW_INSUFFICIENT_MATERIAL = auto()
    DRAW_FIFTY_MOVE = auto()
    DRAW_THREEFOLD_REPETITION = auto()


# Valores relativos usados por MVV-LVA y por el evaluador material.
PIECE_VALUES: dict[PieceType, int] = {
    PieceType.PAWN: 100,
    PieceType.KNIGHT: 320,
    PieceType.BISHOP: 330,
    PieceType.ROOK: 500,
    PieceType.QUEEN: 900,
    PieceType.KING: 20000,
}
