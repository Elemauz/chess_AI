import time

from chess_ai_lab.algorithms.alpha_beta import AlphaBetaSearch
from chess_ai_lab.algorithms.evaluation.material_evaluator import MaterialEvaluator
from chess_ai_lab.algorithms.move_ordering.mvv_lva import MvvLvaOrdering
from chess_ai_lab.datastructures.null_transposition_table import NullTranspositionTable
from chess_ai_lab.datastructures.zobrist_hashing import ZobristHasher
from chess_ai_lab.domain.game_state import GameState
from chess_ai_lab.instrumentation.analysis_event_dispatcher import AnalysisEventDispatcher
from chess_ai_lab.instrumentation.event_bus import EventBus
from chess_ai_lab.instrumentation.instrumented_search import InstrumentedSearch
from chess_ai_lab.instrumentation.metrics_collector import MetricsCollector
from chess_ai_lab.instrumentation.resource_monitor import ResourceMonitor


def test_instrumented_search_feeds_metrics_collector():
    bus = EventBus()
    collector = MetricsCollector()
    dispatcher = AnalysisEventDispatcher(bus, [collector])
    raw_engine = AlphaBetaSearch(
        evaluation_function=MaterialEvaluator(),
        move_ordering=MvvLvaOrdering(),
        transposition_table=NullTranspositionTable(),
        zobrist_hasher=ZobristHasher(seed=1),
    )
    engine = InstrumentedSearch(raw_engine, bus)

    result = engine.find_best_move(GameState(), depth=3)
    dispatcher.drain_and_dispatch()
    snapshot = collector.snapshot()

    assert snapshot.nodes_visited == result.nodes_visited
    assert snapshot.nodes_visited > 0
    assert snapshot.backtracks == result.backtracks
    assert snapshot.best_move_so_far == result.best_move
    assert snapshot.elapsed_current_move > 0
    assert snapshot.recursive_calls == snapshot.nodes_visited
    assert 0.0 <= snapshot.branching_factor


def test_resource_monitor_publishes_samples_consumed_by_metrics_collector():
    bus = EventBus()
    collector = MetricsCollector()
    dispatcher = AnalysisEventDispatcher(bus, [collector])
    monitor = ResourceMonitor(bus, interval_seconds=0.05)
    monitor.start()
    try:
        time.sleep(0.3)
    finally:
        monitor.stop()

    dispatcher.drain_and_dispatch()
    snapshot = collector.snapshot()
    assert snapshot.memory_mb > 0
