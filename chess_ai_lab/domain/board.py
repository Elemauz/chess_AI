"""Board: estado mutable del tablero con make_move/unmake_move (backtracking real, sin clonar).

Genera movimientos pseudo-legales (no filtra jugadas que dejan al propio rey en jaque;
eso es responsabilidad de RulesEngine, que reutiliza make/unmake para simular y revertir).
"""

from dataclasses import dataclass, replace

from chess_ai_lab.domain.enums import Color, MoveType, PieceType
from chess_ai_lab.domain.move import Move
from chess_ai_lab.domain.piece import Piece
from chess_ai_lab.domain.squares import file_of, in_bounds, rank_of, square

_KNIGHT_OFFSETS = [(1, 2), (2, 1), (2, -1), (1, -2), (-1, -2), (-2, -1), (-2, 1), (-1, 2)]
_KING_OFFSETS = [(df, dr) for df in (-1, 0, 1) for dr in (-1, 0, 1) if (df, dr) != (0, 0)]
_BISHOP_DIRECTIONS = [(1, 1), (1, -1), (-1, 1), (-1, -1)]
_ROOK_DIRECTIONS = [(1, 0), (-1, 0), (0, 1), (0, -1)]
_QUEEN_DIRECTIONS = _BISHOP_DIRECTIONS + _ROOK_DIRECTIONS

WHITE_KING_HOME, BLACK_KING_HOME = 4, 60
WHITE_ROOK_QUEENSIDE_HOME, WHITE_ROOK_KINGSIDE_HOME = 0, 7
BLACK_ROOK_QUEENSIDE_HOME, BLACK_ROOK_KINGSIDE_HOME = 56, 63


@dataclass(frozen=True, slots=True)
class CastlingRights:
    white_kingside: bool = True
    white_queenside: bool = True
    black_kingside: bool = True
    black_queenside: bool = True

    def as_tuple(self) -> tuple[bool, bool, bool, bool]:
        return (self.white_kingside, self.white_queenside, self.black_kingside, self.black_queenside)


@dataclass(frozen=True, slots=True)
class UndoInfo:
    move: Move
    captured_piece: Piece | None
    captured_square: int | None
    prev_castling_rights: CastlingRights
    prev_en_passant_square: int | None
    prev_halfmove_clock: int
    rook_from: int | None = None
    rook_to: int | None = None


class Board:
    def __init__(self) -> None:
        self.squares: list[Piece | None] = [None] * 64
        self.side_to_move: Color = Color.WHITE
        self.castling_rights = CastlingRights()
        self.en_passant_square: int | None = None
        self.halfmove_clock = 0
        self.fullmove_number = 1
        self._position_history: list[tuple] = []
        self.setup_initial_position()

    # ------------------------------------------------------------------ setup
    def setup_initial_position(self) -> None:
        self.squares = [None] * 64
        back_rank = [
            PieceType.ROOK, PieceType.KNIGHT, PieceType.BISHOP, PieceType.QUEEN,
            PieceType.KING, PieceType.BISHOP, PieceType.KNIGHT, PieceType.ROOK,
        ]
        for file_index, piece_type in enumerate(back_rank):
            self.squares[square(file_index, 0)] = Piece(Color.WHITE, piece_type)
            self.squares[square(file_index, 7)] = Piece(Color.BLACK, piece_type)
        for file_index in range(8):
            self.squares[square(file_index, 1)] = Piece(Color.WHITE, PieceType.PAWN)
            self.squares[square(file_index, 6)] = Piece(Color.BLACK, PieceType.PAWN)
        self.side_to_move = Color.WHITE
        self.castling_rights = CastlingRights()
        self.en_passant_square = None
        self.halfmove_clock = 0
        self.fullmove_number = 1
        self._position_history = [self._position_key()]

    # ------------------------------------------------------------------ queries
    def piece_at(self, sq: int) -> Piece | None:
        return self.squares[sq]

    def king_square(self, color: Color) -> int:
        target = Piece(color, PieceType.KING)
        for sq, piece in enumerate(self.squares):
            if piece == target:
                return sq
        raise ValueError(f"No hay rey de {color} en el tablero")

    def _position_key(self) -> tuple:
        return (
            tuple(p.symbol if p else "" for p in self.squares),
            self.side_to_move,
            self.castling_rights.as_tuple(),
            self.en_passant_square,
        )

    def repetition_count(self) -> int:
        current = self._position_key()
        return self._position_history.count(current)

    # ------------------------------------------------------------------ make / unmake
    def make_move(self, move: Move) -> UndoInfo:
        captured_piece = move.captured_piece
        captured_square = move.to_square
        rook_from = rook_to = None

        if move.move_type is MoveType.EN_PASSANT:
            direction = 1 if move.piece.color is Color.WHITE else -1
            captured_square = move.to_square - direction * 8
            captured_piece = self.squares[captured_square]
            self.squares[captured_square] = None

        undo = UndoInfo(
            move=move,
            captured_piece=captured_piece,
            captured_square=captured_square if move.is_capture else None,
            prev_castling_rights=self.castling_rights,
            prev_en_passant_square=self.en_passant_square,
            prev_halfmove_clock=self.halfmove_clock,
        )

        self.squares[move.from_square] = None
        placed_piece = move.piece
        if move.is_promotion:
            placed_piece = Piece(move.piece.color, move.promotion_type)
        self.squares[move.to_square] = placed_piece

        if move.move_type in (MoveType.CASTLE_KINGSIDE, MoveType.CASTLE_QUEENSIDE):
            rank_index = rank_of(move.from_square)
            if move.move_type is MoveType.CASTLE_KINGSIDE:
                rook_from, rook_to = square(7, rank_index), square(5, rank_index)
            else:
                rook_from, rook_to = square(0, rank_index), square(3, rank_index)
            self.squares[rook_to] = self.squares[rook_from]
            self.squares[rook_from] = None
            undo = replace(undo, rook_from=rook_from, rook_to=rook_to)

        self.castling_rights = self._updated_castling_rights(move)
        self.en_passant_square = (
            move.en_passant_target if move.move_type is MoveType.DOUBLE_PAWN_PUSH else None
        )

        if move.piece.piece_type is PieceType.PAWN or move.is_capture:
            self.halfmove_clock = 0
        else:
            self.halfmove_clock += 1

        if move.piece.color is Color.BLACK:
            self.fullmove_number += 1

        self.side_to_move = self.side_to_move.opposite
        self._position_history.append(self._position_key())
        return undo

    def unmake_move(self, undo: UndoInfo) -> None:
        move = undo.move
        self._position_history.pop()
        self.side_to_move = self.side_to_move.opposite
        if move.piece.color is Color.BLACK:
            self.fullmove_number -= 1

        self.squares[move.from_square] = move.piece
        self.squares[move.to_square] = None
        if undo.captured_square is not None:
            self.squares[undo.captured_square] = undo.captured_piece

        if undo.rook_from is not None:
            self.squares[undo.rook_from] = self.squares[undo.rook_to]
            self.squares[undo.rook_to] = None

        self.castling_rights = undo.prev_castling_rights
        self.en_passant_square = undo.prev_en_passant_square
        self.halfmove_clock = undo.prev_halfmove_clock

    def _updated_castling_rights(self, move: Move) -> CastlingRights:
        rights = self.castling_rights
        squares_touched = {move.from_square, move.to_square}
        if WHITE_KING_HOME in {move.from_square}:
            rights = replace(rights, white_kingside=False, white_queenside=False)
        if BLACK_KING_HOME in {move.from_square}:
            rights = replace(rights, black_kingside=False, black_queenside=False)
        if WHITE_ROOK_QUEENSIDE_HOME in squares_touched:
            rights = replace(rights, white_queenside=False)
        if WHITE_ROOK_KINGSIDE_HOME in squares_touched:
            rights = replace(rights, white_kingside=False)
        if BLACK_ROOK_QUEENSIDE_HOME in squares_touched:
            rights = replace(rights, black_queenside=False)
        if BLACK_ROOK_KINGSIDE_HOME in squares_touched:
            rights = replace(rights, black_kingside=False)
        return rights

    # ------------------------------------------------------------------ attacks
    def is_square_attacked(self, target_square: int, by_color: Color) -> bool:
        target_file, target_rank = file_of(target_square), rank_of(target_square)

        pawn_direction = -1 if by_color is Color.WHITE else 1
        for df in (-1, 1):
            f, r = target_file + df, target_rank + pawn_direction
            if in_bounds(f, r):
                piece = self.squares[square(f, r)]
                if piece == Piece(by_color, PieceType.PAWN):
                    return True

        for df, dr in _KNIGHT_OFFSETS:
            f, r = target_file + df, target_rank + dr
            if in_bounds(f, r) and self.squares[square(f, r)] == Piece(by_color, PieceType.KNIGHT):
                return True

        for df, dr in _KING_OFFSETS:
            f, r = target_file + df, target_rank + dr
            if in_bounds(f, r) and self.squares[square(f, r)] == Piece(by_color, PieceType.KING):
                return True

        for directions, attacker_types in (
            (_BISHOP_DIRECTIONS, (PieceType.BISHOP, PieceType.QUEEN)),
            (_ROOK_DIRECTIONS, (PieceType.ROOK, PieceType.QUEEN)),
        ):
            for df, dr in directions:
                f, r = target_file + df, target_rank + dr
                while in_bounds(f, r):
                    piece = self.squares[square(f, r)]
                    if piece is not None:
                        if piece.color is by_color and piece.piece_type in attacker_types:
                            return True
                        break
                    f, r = f + df, r + dr
        return False

    def is_in_check(self, color: Color) -> bool:
        return self.is_square_attacked(self.king_square(color), color.opposite)

    # ------------------------------------------------------------------ pseudo-legal generation
    def generate_pseudo_legal_moves(self, color: Color) -> list[Move]:
        moves: list[Move] = []
        for sq, piece in enumerate(self.squares):
            if piece is None or piece.color is not color:
                continue
            if piece.piece_type is PieceType.PAWN:
                moves.extend(self._pawn_moves(sq, piece))
            elif piece.piece_type is PieceType.KNIGHT:
                moves.extend(self._offset_moves(sq, piece, _KNIGHT_OFFSETS))
            elif piece.piece_type is PieceType.KING:
                moves.extend(self._offset_moves(sq, piece, _KING_OFFSETS))
                moves.extend(self._castling_moves(sq, piece))
            elif piece.piece_type is PieceType.BISHOP:
                moves.extend(self._sliding_moves(sq, piece, _BISHOP_DIRECTIONS))
            elif piece.piece_type is PieceType.ROOK:
                moves.extend(self._sliding_moves(sq, piece, _ROOK_DIRECTIONS))
            elif piece.piece_type is PieceType.QUEEN:
                moves.extend(self._sliding_moves(sq, piece, _QUEEN_DIRECTIONS))
        return moves

    def _offset_moves(self, sq: int, piece: Piece, offsets: list[tuple[int, int]]) -> list[Move]:
        moves = []
        file_index, rank_index = file_of(sq), rank_of(sq)
        for df, dr in offsets:
            f, r = file_index + df, rank_index + dr
            if not in_bounds(f, r):
                continue
            target = square(f, r)
            occupant = self.squares[target]
            if occupant is None:
                moves.append(Move(sq, target, piece, MoveType.NORMAL))
            elif occupant.color is not piece.color:
                moves.append(Move(sq, target, piece, MoveType.CAPTURE, captured_piece=occupant))
        return moves

    def _sliding_moves(self, sq: int, piece: Piece, directions: list[tuple[int, int]]) -> list[Move]:
        moves = []
        file_index, rank_index = file_of(sq), rank_of(sq)
        for df, dr in directions:
            f, r = file_index + df, rank_index + dr
            while in_bounds(f, r):
                target = square(f, r)
                occupant = self.squares[target]
                if occupant is None:
                    moves.append(Move(sq, target, piece, MoveType.NORMAL))
                else:
                    if occupant.color is not piece.color:
                        moves.append(Move(sq, target, piece, MoveType.CAPTURE, captured_piece=occupant))
                    break
                f, r = f + df, r + dr
        return moves

    def _pawn_moves(self, sq: int, piece: Piece) -> list[Move]:
        moves = []
        direction = 1 if piece.color is Color.WHITE else -1
        start_rank = 1 if piece.color is Color.WHITE else 6
        promotion_rank = 7 if piece.color is Color.WHITE else 0
        file_index, rank_index = file_of(sq), rank_of(sq)

        one_step_rank = rank_index + direction
        if in_bounds(file_index, one_step_rank) and self.squares[square(file_index, one_step_rank)] is None:
            target = square(file_index, one_step_rank)
            moves.extend(self._pawn_advance_or_promote(sq, target, piece, promotion_rank, one_step_rank))
            two_step_rank = rank_index + 2 * direction
            if rank_index == start_rank and self.squares[square(file_index, two_step_rank)] is None:
                target2 = square(file_index, two_step_rank)
                moves.append(Move(sq, target2, piece, MoveType.DOUBLE_PAWN_PUSH, en_passant_target=square(file_index, rank_index + direction)))

        for df in (-1, 1):
            f, r = file_index + df, rank_index + direction
            if not in_bounds(f, r):
                continue
            target = square(f, r)
            occupant = self.squares[target]
            if occupant is not None and occupant.color is not piece.color:
                moves.extend(self._pawn_capture_or_promote(sq, target, piece, occupant, promotion_rank, r))
            elif target == self.en_passant_square:
                moves.append(Move(sq, target, piece, MoveType.EN_PASSANT))
        return moves

    def _pawn_advance_or_promote(self, sq, target, piece, promotion_rank, target_rank) -> list[Move]:
        if target_rank == promotion_rank:
            return [
                Move(sq, target, piece, MoveType.PROMOTION, promotion_type=pt)
                for pt in (PieceType.QUEEN, PieceType.ROOK, PieceType.BISHOP, PieceType.KNIGHT)
            ]
        return [Move(sq, target, piece, MoveType.NORMAL)]

    def _pawn_capture_or_promote(self, sq, target, piece, captured, promotion_rank, target_rank) -> list[Move]:
        if target_rank == promotion_rank:
            return [
                Move(sq, target, piece, MoveType.PROMOTION_CAPTURE, captured_piece=captured, promotion_type=pt)
                for pt in (PieceType.QUEEN, PieceType.ROOK, PieceType.BISHOP, PieceType.KNIGHT)
            ]
        return [Move(sq, target, piece, MoveType.CAPTURE, captured_piece=captured)]

    def _castling_moves(self, king_square_: int, king: Piece) -> list[Move]:
        moves = []
        color = king.color
        opponent = color.opposite
        rank_index = rank_of(king_square_)
        if self.is_square_attacked(king_square_, opponent):
            return moves

        kingside_right = self.castling_rights.white_kingside if color is Color.WHITE else self.castling_rights.black_kingside
        queenside_right = self.castling_rights.white_queenside if color is Color.WHITE else self.castling_rights.black_queenside

        if kingside_right:
            f_square, g_square = square(5, rank_index), square(6, rank_index)
            h_square = square(7, rank_index)
            if (
                self.squares[f_square] is None
                and self.squares[g_square] is None
                and self.squares[h_square] == Piece(color, PieceType.ROOK)
                and not self.is_square_attacked(f_square, opponent)
                and not self.is_square_attacked(g_square, opponent)
            ):
                moves.append(Move(king_square_, g_square, king, MoveType.CASTLE_KINGSIDE))

        if queenside_right:
            d_square, c_square, b_square = square(3, rank_index), square(2, rank_index), square(1, rank_index)
            a_square = square(0, rank_index)
            if (
                self.squares[d_square] is None
                and self.squares[c_square] is None
                and self.squares[b_square] is None
                and self.squares[a_square] == Piece(color, PieceType.ROOK)
                and not self.is_square_attacked(d_square, opponent)
                and not self.is_square_attacked(c_square, opponent)
            ):
                moves.append(Move(king_square_, c_square, king, MoveType.CASTLE_QUEENSIDE))
        return moves
