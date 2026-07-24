"""NativeBoardAdapter probado a traves de RulesEngine/GameState SIN MODIFICAR --
exactamente como lo usaria el modo Hibrido. Se salta si el modulo nativo no esta
compilado."""

import random

import pytest

from chess_ai_lab.algorithms import native as native_bridge
from chess_ai_lab.algorithms.native.native_board_adapter import NativeBoardAdapter
from chess_ai_lab.domain.board import Board
from chess_ai_lab.domain.board_protocol import BoardLike
from chess_ai_lab.domain.game_state import GameState
from chess_ai_lab.domain.rules_engine import RulesEngine

pytestmark = pytest.mark.skipif(
    not native_bridge.is_available(), reason="motor nativo no compilado (ver native/README.md)"
)

KNOWN_PERFT_FROM_START = {1: 20, 2: 400, 3: 8902}


def _perft(board, rules: RulesEngine, depth: int) -> int:
    if depth == 0:
        return 1
    count = 0
    for move in rules.generate_legal_moves(board, board.side_to_move):
        undo = board.make_move(move)
        count += _perft(board, rules, depth - 1)
        board.unmake_move(undo)
    return count


def test_native_board_adapter_satisfies_board_like_protocol():
    m = native_bridge.get_native_module()
    adapter = NativeBoardAdapter(m, m.Board())
    assert isinstance(adapter, BoardLike)


@pytest.mark.parametrize("depth,expected", list(KNOWN_PERFT_FROM_START.items()))
def test_perft_through_rules_engine_against_native_adapter(depth, expected):
    m = native_bridge.get_native_module()
    adapter = NativeBoardAdapter(m, m.Board())
    rules = RulesEngine()
    assert _perft(adapter, rules, depth) == expected


def test_gamestate_over_native_adapter_matches_gamestate_over_python_board():
    m = native_bridge.get_native_module()
    rng = random.Random(99)

    python_state = GameState()
    native_state = GameState(board=NativeBoardAdapter(m, m.Board()), rules=RulesEngine())

    for _ in range(30):
        legal = python_state.legal_moves()
        if not legal or python_state.is_game_over():
            break
        move = rng.choice(legal)

        native_legal = native_state.legal_moves()
        native_move = next(
            nm for nm in native_legal
            if nm.from_square == move.from_square and nm.to_square == move.to_square
            and nm.promotion_type == move.promotion_type
        )

        python_state.play_move(move)
        native_state.play_move(native_move)

        assert python_state.side_to_move == native_state.side_to_move
        assert python_state.is_game_over() == native_state.is_game_over()
        assert [p for p in python_state.board.squares] == [p for p in native_state.board.squares]
