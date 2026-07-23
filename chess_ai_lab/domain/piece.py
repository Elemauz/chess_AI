"""Representacion inmutable de una pieza de ajedrez."""

from dataclasses import dataclass

from chess_ai_lab.domain.enums import Color, PieceType

_SYMBOLS = {
    (Color.WHITE, PieceType.PAWN): "P",
    (Color.WHITE, PieceType.KNIGHT): "N",
    (Color.WHITE, PieceType.BISHOP): "B",
    (Color.WHITE, PieceType.ROOK): "R",
    (Color.WHITE, PieceType.QUEEN): "Q",
    (Color.WHITE, PieceType.KING): "K",
    (Color.BLACK, PieceType.PAWN): "p",
    (Color.BLACK, PieceType.KNIGHT): "n",
    (Color.BLACK, PieceType.BISHOP): "b",
    (Color.BLACK, PieceType.ROOK): "r",
    (Color.BLACK, PieceType.QUEEN): "q",
    (Color.BLACK, PieceType.KING): "k",
}


@dataclass(frozen=True, slots=True)
class Piece:
    color: Color
    piece_type: PieceType

    @property
    def symbol(self) -> str:
        return _SYMBOLS[(self.color, self.piece_type)]

    @staticmethod
    def from_symbol(symbol: str) -> "Piece":
        color = Color.WHITE if symbol.isupper() else Color.BLACK
        type_by_letter = {
            "P": PieceType.PAWN,
            "N": PieceType.KNIGHT,
            "B": PieceType.BISHOP,
            "R": PieceType.ROOK,
            "Q": PieceType.QUEEN,
            "K": PieceType.KING,
        }
        return Piece(color, type_by_letter[symbol.upper()])

    def __repr__(self) -> str:
        return self.symbol
