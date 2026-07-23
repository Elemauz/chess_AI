from chess_ai_lab.algorithms.alpha_beta import AlphaBetaSearch
from chess_ai_lab.algorithms.evaluation.material_evaluator import MaterialEvaluator
from chess_ai_lab.algorithms.minimax import MinimaxSearch
from chess_ai_lab.algorithms.move_ordering.mvv_lva import MvvLvaOrdering
from chess_ai_lab.algorithms.move_ordering.null_move_ordering import NullMoveOrdering
from chess_ai_lab.datastructures.null_transposition_table import NullTranspositionTable
from chess_ai_lab.datastructures.transposition_table import TranspositionTable
from chess_ai_lab.datastructures.zobrist_hashing import ZobristHasher
from chess_ai_lab.domain.game_state import GameState


def _make(algorithm_cls, move_ordering, tt):
    return algorithm_cls(
        evaluation_function=MaterialEvaluator(),
        move_ordering=move_ordering,
        transposition_table=tt,
        zobrist_hasher=ZobristHasher(seed=1),
    )


def test_minimax_and_alpha_beta_agree_on_value_without_tt():
    state = GameState()
    minimax = _make(MinimaxSearch, NullMoveOrdering(), NullTranspositionTable())
    alpha_beta = _make(AlphaBetaSearch, NullMoveOrdering(), NullTranspositionTable())

    minimax_result = minimax.find_best_move(state, depth=3)
    alpha_beta_result = alpha_beta.find_best_move(state, depth=3)

    assert alpha_beta_result.value == minimax_result.value
    assert alpha_beta_result.nodes_visited < minimax_result.nodes_visited
    assert alpha_beta_result.nodes_pruned > 0


def test_move_ordering_does_not_change_alpha_beta_value():
    state = GameState()
    plain = _make(AlphaBetaSearch, NullMoveOrdering(), NullTranspositionTable())
    ordered = _make(AlphaBetaSearch, MvvLvaOrdering(), NullTranspositionTable())

    plain_result = plain.find_best_move(state, depth=3)
    ordered_result = ordered.find_best_move(state, depth=3)

    assert plain_result.value == ordered_result.value
    assert ordered_result.nodes_visited <= plain_result.nodes_visited


def test_transposition_table_does_not_change_value_and_registers_hits():
    state = GameState()
    tt = TranspositionTable()
    engine = _make(AlphaBetaSearch, MvvLvaOrdering(), tt)
    baseline = _make(AlphaBetaSearch, MvvLvaOrdering(), NullTranspositionTable())

    result = engine.find_best_move(state, depth=3)
    baseline_result = baseline.find_best_move(state, depth=3)

    assert result.value == baseline_result.value
    assert len(tt) > 0


def test_board_is_restored_after_search_depth_3():
    state = GameState()
    squares_before = list(state.board.squares)
    side_before = state.board.side_to_move
    engine = _make(AlphaBetaSearch, MvvLvaOrdering(), TranspositionTable())
    engine.find_best_move(state, depth=3)
    assert state.board.squares == squares_before
    assert state.board.side_to_move == side_before
    assert state.move_history == []


def test_on_event_callback_receives_raw_tuples():
    events = []
    engine = AlphaBetaSearch(
        evaluation_function=MaterialEvaluator(),
        move_ordering=NullMoveOrdering(),
        transposition_table=NullTranspositionTable(),
        zobrist_hasher=ZobristHasher(seed=1),
        on_event=lambda name, payload: events.append(name),
    )
    engine.find_best_move(GameState(), depth=2)
    assert "node_visited" in events
    assert "node_evaluated" in events
    assert "search_completed" in events
