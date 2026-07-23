"""Move: value object que describe una jugada. Actua como Command (make/unmake vive en Board)."""

from dataclasses import dataclass

from chess_ai_lab.domain.enums import MoveType, PieceType
from chess_ai_lab.domain.piece import Piece
from chess_ai_lab.domain.squares import square_name


@dataclass(frozen=True, slots=True)
class Move:
    from_square: int
    to_square: int
    piece: Piece
    move_type: MoveType = MoveType.NORMAL
    captured_piece: Piece | None = None
    promotion_type: PieceType | None = None
    en_passant_target: int | None = None

    @property
    def is_capture(self) -> bool:
        return self.move_type in (
            MoveType.CAPTURE,
            MoveType.EN_PASSANT,
            MoveType.PROMOTION_CAPTURE,
        )

    @property
    def is_promotion(self) -> bool:
        return self.move_type in (MoveType.PROMOTION, MoveType.PROMOTION_CAPTURE)

    def uci(self) -> str:
        promo = ""
        if self.promotion_type is not None:
            promo = Piece(self.piece.color, self.promotion_type).symbol.lower()
        return f"{square_name(self.from_square)}{square_name(self.to_square)}{promo}"

    def __repr__(self) -> str:
        return self.uci()
