"""Equivalencia Board Python vs NativeBoard (motor C++). Se saltan por completo si el
modulo nativo no esta compilado (ver native/README.md) -- no deben romper la suite
en una maquina sin toolchain C++."""

import random

import pytest

from chess_ai_lab.algorithms import native as native_bridge
from chess_ai_lab.algorithms.native import snapshot
from chess_ai_lab.domain.board import Board
from chess_ai_lab.domain.rules_engine import RulesEngine

pytestmark = pytest.mark.skipif(
    not native_bridge.is_available(), reason="motor nativo no compilado (ver native/README.md)"
)

KNOWN_PERFT_FROM_START = {1: 20, 2: 400, 3: 8902, 4: 197281}


def _native_module():
    return native_bridge.get_native_module()


def _native_perft(native_board, color, depth, m):
    if depth == 0:
        return 1
    count = 0
    for move in m.rules.generate_legal_moves(native_board, color):
        undo = native_board.make_move(move)
        opponent = m.Color.BLACK if color == m.Color.WHITE else m.Color.WHITE
        count += _native_perft(native_board, opponent, depth - 1, m)
        native_board.unmake_move(undo)
    return count


@pytest.mark.parametrize("depth,expected", list(KNOWN_PERFT_FROM_START.items()))
def test_native_perft_matches_known_values(depth, expected):
    m = _native_module()
    board = m.Board()
    assert _native_perft(board, m.Color.WHITE, depth, m) == expected


def _find_native_move(native_moves, python_move):
    for nm in native_moves:
        if nm.from_square == python_move.from_square and nm.to_square == python_move.to_square:
            same_promo = (
                (not nm.has_promotion and python_move.promotion_type is None)
                or (nm.has_promotion and python_move.promotion_type is not None
                    and int(nm.promotion_type) == python_move.promotion_type.value)
            )
            if same_promo:
                return nm
    raise AssertionError(f"No se encontro jugada nativa equivalente a {python_move.uci()}")


def _assert_boards_match(py_board, native_board):
    assert snapshot.squares_to_codes(py_board.squares) == list(native_board.squares)
    assert py_board.side_to_move.value == int(native_board.side_to_move)
    assert py_board.castling_rights == snapshot.from_native_castling(native_board.castling_rights)
    expected_ep = py_board.en_passant_square if py_board.en_passant_square is not None else -1
    assert expected_ep == native_board.en_passant_square
    assert py_board.halfmove_clock == native_board.halfmove_clock
    assert py_board.fullmove_number == native_board.fullmove_number
    assert py_board.repetition_count() == native_board.repetition_count()


def test_native_board_matches_python_across_random_game_with_undo():
    m = _native_module()
    rng = random.Random(2024)
    py_board = Board()
    rules = RulesEngine()
    native_board = snapshot.board_to_native(py_board, m)

    _assert_boards_match(py_board, native_board)

    undo_stack = []
    for _ in range(40):
        legal = rules.generate_legal_moves(py_board, py_board.side_to_move)
        if not legal:
            break
        move = rng.choice(legal)
        native_color = snapshot.to_native_color(py_board.side_to_move, m)
        native_moves = native_board.generate_pseudo_legal_moves(native_color)
        native_move = _find_native_move(native_moves, move)

        py_undo = py_board.make_move(move)
        native_undo = native_board.make_move(native_move)
        undo_stack.append((py_undo, native_undo))

        _assert_boards_match(py_board, native_board)

    for py_undo, native_undo in reversed(undo_stack):
        py_board.unmake_move(py_undo)
        native_board.unmake_move(native_undo)
        _assert_boards_match(py_board, native_board)


def test_native_move_and_undo_conversion_roundtrip_to_domain_types():
    m = _native_module()
    native_board = m.Board()
    native_moves = native_board.generate_pseudo_legal_moves(m.Color.WHITE)
    python_moves = [snapshot.native_move_to_move(nm) for nm in native_moves]
    assert len(python_moves) == 20
    assert all(mv.piece.color.name == "WHITE" for mv in python_moves)

    native_move = native_moves[0]
    native_undo = native_board.make_move(native_move)
    undo_info = snapshot.native_undo_to_undo(native_undo)
    assert undo_info.move.from_square == native_move.from_square
    native_board.unmake_move(native_undo)
