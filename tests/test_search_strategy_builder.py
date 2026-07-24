from chess_ai_lab.algorithms.alpha_beta import AlphaBetaSearch
from chess_ai_lab.algorithms.minimax import MinimaxSearch
from chess_ai_lab.algorithms.move_ordering.composite_move_ordering import CompositeMoveOrdering
from chess_ai_lab.algorithms.move_ordering.null_move_ordering import NullMoveOrdering
from chess_ai_lab.application.experiment_config import ExperimentConfig
from chess_ai_lab.application.search_strategy_builder import build_search_components
from chess_ai_lab.datastructures.null_transposition_table import NullTranspositionTable
from chess_ai_lab.datastructures.transposition_table import TranspositionTable
from chess_ai_lab.domain.game_state import GameState
from tests.conftest import drain_components


def test_builder_wires_alpha_beta_with_all_toggles_enabled():
    config = ExperimentConfig(search_depth=2)
    components = build_search_components(config)

    assert isinstance(components.strategy.wrapped, AlphaBetaSearch)
    assert isinstance(components.transposition_table, TranspositionTable)
    assert isinstance(components.strategy.wrapped.move_ordering, CompositeMoveOrdering)
    assert components.search_tree is not None
    assert components.search_graph is not None
    assert components.avl_index is not None

    result = components.strategy.find_best_move(GameState(), depth=config.search_depth)
    drain_components(components)
    snapshot = components.metrics_collector.snapshot()
    assert result.best_move is not None
    assert snapshot.nodes_visited == result.nodes_visited


def test_builder_respects_disabled_toggles():
    config = ExperimentConfig(
        enable_alpha_beta_pruning=False,
        enable_transposition_table=False,
        enable_move_ordering=False,
        enable_avl_index=False,
        show_search_tree=False,
        show_state_graph=False,
        search_depth=2,
    )
    components = build_search_components(config)

    assert isinstance(components.strategy.wrapped, MinimaxSearch)
    assert isinstance(components.transposition_table, NullTranspositionTable)
    assert isinstance(components.strategy.wrapped.move_ordering, NullMoveOrdering)
    assert components.search_tree is None
    assert components.search_graph is None
    assert components.avl_index is None


def test_builder_disabling_zobrist_disables_transposition_table_even_if_requested():
    config = ExperimentConfig(enable_transposition_table=True, enable_zobrist_hashing=False, search_depth=2)
    components = build_search_components(config)
    assert isinstance(components.transposition_table, NullTranspositionTable)


def test_transposition_table_hits_are_reflected_in_metrics():
    config = ExperimentConfig(search_depth=3)
    components = build_search_components(config)
    components.strategy.find_best_move(GameState(), depth=config.search_depth)
    drain_components(components)
    snapshot = components.metrics_collector.snapshot()
    assert (snapshot.tt_hits + snapshot.tt_misses) > 0
    assert snapshot.tt_stores > 0
