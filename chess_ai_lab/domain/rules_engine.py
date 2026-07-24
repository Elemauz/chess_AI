"""RulesEngine: legalidad de jugadas y condiciones de fin de partida.

Se mantiene separado de Board para que Board solo conozca "como se mueven las piezas"
y RulesEngine conozca "que jugadas son legales" (no dejar al propio rey en jaque) y
"cuando termina la partida". Reutiliza make_move/unmake_move de Board para simular
cada jugada pseudo-legal sin necesidad de clonar el tablero.
"""

from chess_ai_lab.domain.board_protocol import BoardLike
from chess_ai_lab.domain.enums import Color, GameResult, PieceType
from chess_ai_lab.domain.move import Move

_MINOR_PIECES = (PieceType.KNIGHT, PieceType.BISHOP)


class RulesEngine:
    def generate_legal_moves(self, board: BoardLike, color: Color) -> list[Move]:
        legal_moves = []
        for move in board.generate_pseudo_legal_moves(color):
            undo = board.make_move(move)
            if not board.is_in_check(color):
                legal_moves.append(move)
            board.unmake_move(undo)
        return legal_moves

    def is_in_check(self, board: BoardLike, color: Color) -> bool:
        return board.is_in_check(color)

    def is_checkmate(self, board: BoardLike, color: Color) -> bool:
        return board.is_in_check(color) and not self.generate_legal_moves(board, color)

    def is_stalemate(self, board: BoardLike, color: Color) -> bool:
        return not board.is_in_check(color) and not self.generate_legal_moves(board, color)

    def is_fifty_move_draw(self, board: BoardLike) -> bool:
        return board.halfmove_clock >= 100  # 100 medios-movimientos = 50 jugadas completas

    def is_threefold_repetition(self, board: BoardLike) -> bool:
        return board.repetition_count() >= 3

    def is_insufficient_material(self, board: BoardLike) -> bool:
        pieces = [p for p in board.squares if p is not None]
        non_king = [p for p in pieces if p.piece_type is not PieceType.KING]
        if not non_king:
            return True
        if len(non_king) == 1 and non_king[0].piece_type in _MINOR_PIECES:
            return True
        return False

    def game_result(self, board: BoardLike, side_to_move: Color) -> GameResult:
        if self.is_checkmate(board, side_to_move):
            return GameResult.BLACK_WINS if side_to_move is Color.WHITE else GameResult.WHITE_WINS
        if self.is_stalemate(board, side_to_move):
            return GameResult.DRAW_STALEMATE
        if self.is_fifty_move_draw(board):
            return GameResult.DRAW_FIFTY_MOVE
        if self.is_threefold_repetition(board):
            return GameResult.DRAW_THREEFOLD_REPETITION
        if self.is_insufficient_material(board):
            return GameResult.DRAW_INSUFFICIENT_MATERIAL
        return GameResult.IN_PROGRESS

    def is_game_over(self, board: BoardLike, side_to_move: Color) -> bool:
        return self.game_result(board, side_to_move) is not GameResult.IN_PROGRESS
