"""Perft: prueba de correccion estandar para motores de ajedrez (conteo de nodos por profundidad)."""

import pytest

from chess_ai_lab.domain.board import Board
from chess_ai_lab.domain.rules_engine import RulesEngine

KNOWN_PERFT_FROM_START = {1: 20, 2: 400, 3: 8902}


def perft(board: Board, rules: RulesEngine, depth: int) -> int:
    if depth == 0:
        return 1
    count = 0
    for move in rules.generate_legal_moves(board, board.side_to_move):
        undo = board.make_move(move)
        count += perft(board, rules, depth - 1)
        board.unmake_move(undo)
    return count


@pytest.mark.parametrize("depth,expected", list(KNOWN_PERFT_FROM_START.items()))
def test_perft_from_start(depth, expected):
    board = Board()
    rules = RulesEngine()
    assert perft(board, rules, depth) == expected


def test_board_unchanged_after_perft():
    board = Board()
    rules = RulesEngine()
    squares_before = list(board.squares)
    perft(board, rules, 3)
    assert board.squares == squares_before
    assert board.side_to_move.name == "WHITE"
