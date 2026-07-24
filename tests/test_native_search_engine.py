"""Motor de busqueda nativo (Fase 4): Minimax/AlphaBeta/Eval/MoveOrdering/TT en C++,
comparado contra las clases Python via el SearchStrategy comun. Se salta si el motor
nativo no esta compilado."""

import pytest

from chess_ai_lab.algorithms import native as native_bridge
from chess_ai_lab.algorithms.alpha_beta import AlphaBetaSearch
from chess_ai_lab.algorithms.engine_backend import EngineBackend
from chess_ai_lab.algorithms.evaluation.material_evaluator import MaterialEvaluator
from chess_ai_lab.algorithms.minimax import MinimaxSearch
from chess_ai_lab.algorithms.move_ordering.null_move_ordering import NullMoveOrdering
from chess_ai_lab.algorithms.native.native_search_strategy import NativeSearchStrategy
from chess_ai_lab.application.experiment_config import ExperimentConfig
from chess_ai_lab.application.search_strategy_builder import build_search_components
from chess_ai_lab.datastructures.null_transposition_table import NullTranspositionTable
from chess_ai_lab.datastructures.zobrist_hashing import ZobristHasher
from chess_ai_lab.domain.game_state import GameState
from tests.conftest import drain_components

pytestmark = pytest.mark.skipif(
    not native_bridge.is_available(), reason="motor nativo no compilado (ver native/README.md)"
)


def _native_module():
    return native_bridge.get_native_module()


def test_native_alpha_beta_matches_python_alpha_beta_value_no_tt_no_ordering():
    m = _native_module()
    python_engine = AlphaBetaSearch(
        evaluation_function=MaterialEvaluator(),
        move_ordering=NullMoveOrdering(),
        transposition_table=NullTranspositionTable(),
        zobrist_hasher=ZobristHasher(seed=1),
    )
    native_engine = NativeSearchStrategy(
        m, use_alpha_beta=True, use_transposition_table=False, use_mvv_lva=False,
        use_killer_moves=False, use_history_heuristic=False, evaluator_name="material",
    )

    python_result = python_engine.find_best_move(GameState(), depth=3)
    native_result = native_engine.find_best_move(GameState(), depth=3)

    assert python_result.value == native_result.value
    assert python_result.nodes_visited == native_result.nodes_visited
    assert python_result.nodes_pruned == native_result.nodes_pruned


def test_native_minimax_matches_python_minimax_value_and_node_count():
    m = _native_module()
    python_engine = MinimaxSearch(
        evaluation_function=MaterialEvaluator(),
        move_ordering=NullMoveOrdering(),
        transposition_table=NullTranspositionTable(),
        zobrist_hasher=ZobristHasher(seed=1),
    )
    native_engine = NativeSearchStrategy(
        m, use_alpha_beta=False, use_transposition_table=False, use_mvv_lva=False,
        use_killer_moves=False, use_history_heuristic=False, evaluator_name="material",
    )

    python_result = python_engine.find_best_move(GameState(), depth=3)
    native_result = native_engine.find_best_move(GameState(), depth=3)

    assert python_result.value == native_result.value
    assert python_result.nodes_visited == native_result.nodes_visited
    assert native_result.nodes_pruned == 0  # Minimax puro: sin poda en ningun lado


def test_native_evaluators_match_python_evaluators_on_several_positions():
    from chess_ai_lab.algorithms.evaluation.positional_evaluator import PositionalEvaluator
    from chess_ai_lab.algorithms.native import snapshot

    m = _native_module()
    state = GameState()
    rules = state.rules
    positions = [state.board]
    import random
    rng = random.Random(3)
    for _ in range(15):
        legal = rules.generate_legal_moves(state.board, state.board.side_to_move)
        if not legal:
            break
        state.board.make_move(rng.choice(legal))
        positions.append(state.board)

    material_eval = MaterialEvaluator()
    positional_eval = PositionalEvaluator()
    for board in positions:
        native_board = snapshot.board_to_native(board, m)
        assert m.evaluate_material(native_board) == pytest.approx(material_eval.evaluate(GameState(board=board)))
        assert m.evaluate_positional(native_board) == pytest.approx(positional_eval.evaluate(GameState(board=board)))


def test_native_search_events_reach_metrics_collector_via_builder():
    config = ExperimentConfig(engine_backend=EngineBackend.CPP, search_depth=2)
    components = build_search_components(config)
    result = components.strategy.find_best_move(GameState(), depth=2)
    drain_components(components)
    snapshot_metrics = components.metrics_collector.snapshot()

    assert result.best_move is not None
    assert snapshot_metrics.nodes_visited == result.nodes_visited
    assert snapshot_metrics.best_move_so_far == result.best_move
    assert snapshot_metrics.elapsed_current_move > 0


def test_native_transposition_table_gets_used_when_enabled():
    m = _native_module()
    engine = NativeSearchStrategy(m, use_transposition_table=True, evaluator_name="material")
    engine.find_best_move(GameState(), depth=3)
    assert engine.transposition_table_size > 0
