"""Hash de Zobrist: identificador (casi) unico de una posicion, usado como clave de la
Tabla de Transposicion.

Provee dos formas de calcularlo:
- `compute_hash(board)`: recorre las 64 casillas, O(64). Se usa para (re)sembrar el hash
  al iniciar una busqueda o para verificarlo.
- `update_hash(...)`: actualizacion incremental O(1) a partir del hash anterior y la
  jugada aplicada (XOR de las claves que cambian), evitando recomputar todo el tablero
  en cada nodo del arbol de busqueda.
"""

import random

from chess_ai_lab.domain.board import Board, CastlingRights, UndoInfo
from chess_ai_lab.domain.enums import Color, PieceType
from chess_ai_lab.domain.move import Move
from chess_ai_lab.domain.piece import Piece

_PIECE_TYPES = list(PieceType)
_COLORS = list(Color)


class ZobristHasher:
    def __init__(self, seed: int = 20240523) -> None:
        rng = random.Random(seed)
        self._piece_keys: dict[tuple[int, Color, PieceType], int] = {
            (sq, color, piece_type): rng.getrandbits(64)
            for sq in range(64)
            for color in _COLORS
            for piece_type in _PIECE_TYPES
        }
        self._en_passant_keys: dict[int, int] = {sq: rng.getrandbits(64) for sq in range(64)}
        self._castling_keys = {
            "white_kingside": rng.getrandbits(64),
            "white_queenside": rng.getrandbits(64),
            "black_kingside": rng.getrandbits(64),
            "black_queenside": rng.getrandbits(64),
        }
        self._side_key = rng.getrandbits(64)

    def _piece_key(self, sq: int, piece: Piece) -> int:
        return self._piece_keys[(sq, piece.color, piece.piece_type)]

    def _castling_key(self, rights: CastlingRights) -> int:
        key = 0
        if rights.white_kingside:
            key ^= self._castling_keys["white_kingside"]
        if rights.white_queenside:
            key ^= self._castling_keys["white_queenside"]
        if rights.black_kingside:
            key ^= self._castling_keys["black_kingside"]
        if rights.black_queenside:
            key ^= self._castling_keys["black_queenside"]
        return key

    def compute_hash(self, board: Board) -> int:
        h = 0
        for sq, piece in enumerate(board.squares):
            if piece is not None:
                h ^= self._piece_key(sq, piece)
        if board.side_to_move is Color.BLACK:
            h ^= self._side_key
        h ^= self._castling_key(board.castling_rights)
        if board.en_passant_square is not None:
            h ^= self._en_passant_keys[board.en_passant_square]
        return h

    def update_hash(self, prev_hash: int, move: Move, undo: UndoInfo, board_after: Board) -> int:
        h = prev_hash
        h ^= self._piece_key(move.from_square, move.piece)
        final_piece = Piece(move.piece.color, move.promotion_type) if move.is_promotion else move.piece
        h ^= self._piece_key(move.to_square, final_piece)
        if undo.captured_square is not None:
            h ^= self._piece_key(undo.captured_square, undo.captured_piece)
        if undo.rook_from is not None:
            rook = Piece(move.piece.color, PieceType.ROOK)
            h ^= self._piece_key(undo.rook_from, rook)
            h ^= self._piece_key(undo.rook_to, rook)
        h ^= self._side_key
        h ^= self._castling_key(undo.prev_castling_rights)
        h ^= self._castling_key(board_after.castling_rights)
        if undo.prev_en_passant_square is not None:
            h ^= self._en_passant_keys[undo.prev_en_passant_square]
        if board_after.en_passant_square is not None:
            h ^= self._en_passant_keys[board_after.en_passant_square]
        return h
