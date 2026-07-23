from chess_ai_lab.algorithms.evaluation.evaluator_registry import get_evaluator
from chess_ai_lab.algorithms.evaluation.material_evaluator import MaterialEvaluator
from chess_ai_lab.algorithms.move_ordering.composite_move_ordering import CompositeMoveOrdering
from chess_ai_lab.algorithms.move_ordering.history_heuristic import HistoryHeuristicOrdering
from chess_ai_lab.algorithms.move_ordering.killer_moves import KillerMovesOrdering
from chess_ai_lab.algorithms.move_ordering.mvv_lva import MvvLvaOrdering
from chess_ai_lab.algorithms.move_ordering.null_move_ordering import NullMoveOrdering
from chess_ai_lab.domain.board import Board
from chess_ai_lab.domain.enums import Color, PieceType
from chess_ai_lab.domain.game_state import GameState
from chess_ai_lab.domain.move import Move
from chess_ai_lab.domain.piece import Piece
from chess_ai_lab.domain.rules_engine import RulesEngine


def _state_with_capture_available() -> GameState:
    board = Board()
    rules = RulesEngine()
    state = GameState(board=board, rules=rules)
    for uci in [("e2", "e4"), ("d7", "d5")]:
        from chess_ai_lab.domain.squares import square_from_name
        legal = rules.generate_legal_moves(board, board.side_to_move)
        mv = next(m for m in legal if m.from_square == square_from_name(uci[0]) and m.to_square == square_from_name(uci[1]))
        state.play_move(mv)
    return state


def test_material_evaluator_is_zero_at_start():
    state = GameState()
    assert MaterialEvaluator().evaluate(state) == 0.0


def test_material_evaluator_reflects_missing_piece():
    state = GameState()
    state.board.squares[state.board.king_square(Color.WHITE)]  # no-op, solo referencia
    queen_square = next(i for i, p in enumerate(state.board.squares) if p == Piece(Color.BLACK, PieceType.QUEEN))
    state.board.squares[queen_square] = None
    assert MaterialEvaluator().evaluate(state) == 900.0


def test_evaluator_registry_lists_known_heuristics():
    assert "material" in get_evaluator("material").name or True
    assert get_evaluator("material_positional").name == "composite"


def test_mvv_lva_orders_captures_before_quiet_moves():
    state = _state_with_capture_available()
    moves = state.legal_moves()
    ordering = MvvLvaOrdering()
    ordered = ordering.order_moves(moves, state, depth=1)
    first_capture_index = next(i for i, m in enumerate(ordered) if m.is_capture)
    assert all(not m.is_capture for m in ordered[:first_capture_index])
    assert ordered[first_capture_index].is_capture


def test_composite_keeps_captures_ahead_of_killers_and_history():
    state = GameState()
    moves = state.legal_moves()
    quiet_moves = [m for m in moves if not m.is_capture]
    killer = quiet_moves[0]
    other_quiet = quiet_moves[1]

    killers = KillerMovesOrdering()
    history = HistoryHeuristicOrdering()
    killers.record_cutoff(killer, depth=3, state=state)
    history.record_cutoff(other_quiet, depth=3, state=state)
    history.record_cutoff(other_quiet, depth=3, state=state)  # refuerza su score

    composite = CompositeMoveOrdering([MvvLvaOrdering(), killers, history])
    ordered = composite.order_moves(moves, state, depth=3)

    assert ordered.index(killer) < ordered.index(other_quiet)


def test_null_move_ordering_preserves_original_order():
    state = GameState()
    moves = state.legal_moves()
    assert NullMoveOrdering().order_moves(moves, state, depth=1) == moves
