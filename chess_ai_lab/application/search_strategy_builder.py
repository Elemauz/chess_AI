"""SearchStrategyBuilder: unico lugar que traduce un ExperimentConfig en el pipeline
de objetos concreto (Factory/Builder). Aqui -y solo aqui- se decide que implementacion
real o Null Object se inyecta por cada toggle, de modo que AlphaBetaSearch/MinimaxSearch
jamas necesitan un `if config...` interno.

Devuelve un SearchComponents: ademas del SearchStrategy ya instrumentado, expone las
estructuras auxiliares (arbol, grafo, indice AVL, metricas) que la Analysis UI
necesita leer -- SIN suscribirlas a nada. Alimentarlas de forma segura (un unico
hilo consumidor) es responsabilidad de quien las use, ver
instrumentation/analysis_event_dispatcher.py.
"""

from dataclasses import dataclass

from chess_ai_lab.algorithms import native as native_bridge
from chess_ai_lab.algorithms.alpha_beta import AlphaBetaSearch
from chess_ai_lab.algorithms.engine_backend import EngineBackend
from chess_ai_lab.algorithms.evaluation.evaluator_registry import get_evaluator
from chess_ai_lab.algorithms.minimax import MinimaxSearch
from chess_ai_lab.algorithms.move_ordering.composite_move_ordering import CompositeMoveOrdering
from chess_ai_lab.algorithms.move_ordering.history_heuristic import HistoryHeuristicOrdering
from chess_ai_lab.algorithms.move_ordering.killer_moves import KillerMovesOrdering
from chess_ai_lab.algorithms.move_ordering.move_ordering_strategy import MoveOrderingStrategy
from chess_ai_lab.algorithms.move_ordering.mvv_lva import MvvLvaOrdering
from chess_ai_lab.algorithms.move_ordering.null_move_ordering import NullMoveOrdering
from chess_ai_lab.algorithms.native.hybrid_search_strategy import HybridSearchStrategy
from chess_ai_lab.algorithms.native.native_search_strategy import NativeSearchStrategy
from chess_ai_lab.algorithms.search_strategy import SearchStrategy
from chess_ai_lab.application.experiment_config import ExperimentConfig
from chess_ai_lab.datastructures.avl_position_index import AvlPositionIndex
from chess_ai_lab.datastructures.null_transposition_table import NullTranspositionTable
from chess_ai_lab.datastructures.search_graph import SearchGraph
from chess_ai_lab.datastructures.search_tree import SearchTree
from chess_ai_lab.datastructures.transposition_table import TranspositionTable, TranspositionTableInterface
from chess_ai_lab.datastructures.zobrist_hashing import ZobristHasher
from chess_ai_lab.instrumentation.event_bus import EventBus
from chess_ai_lab.instrumentation.events import AvlOperationPerformed, TranspositionTableProbed, TranspositionTableStored
from chess_ai_lab.instrumentation.instrumented_search import InstrumentedSearch
from chess_ai_lab.instrumentation.metrics_collector import MetricsCollector


@dataclass
class SearchComponents:
    strategy: SearchStrategy
    event_bus: EventBus
    metrics_collector: MetricsCollector
    transposition_table: TranspositionTableInterface
    search_tree: SearchTree | None
    search_graph: SearchGraph | None
    avl_index: AvlPositionIndex | None


def build_search_components(config: ExperimentConfig, event_bus: EventBus | None = None) -> SearchComponents:
    """Construye los componentes pero NO los suscribe a nada: MetricsCollector,
    SearchTree, SearchGraph y AvlPositionIndex solo se alimentan cuando alguien los
    conecta a un AnalysisEventDispatcher (ver ui/analysis/analysis_window.py), que
    garantiza que siempre se mute desde un unico hilo. Esta capa (application) no
    sabe ni le importa desde que hilo se van a leer -- esa es una decision de la UI."""
    event_bus = event_bus or EventBus()
    metrics_collector = MetricsCollector()

    transposition_table: TranspositionTableInterface
    if config.engine_backend is EngineBackend.CPP:
        strategy, transposition_table = _build_cpp_strategy(config, event_bus)
    elif config.engine_backend is EngineBackend.BENCHMARK:
        raise NotImplementedError(
            "El modo Benchmark no arma un SearchStrategy de partida: "
            "usa application.benchmark_service desde la Configuration UI."
        )
    else:
        strategy, transposition_table = _build_python_or_hybrid_strategy(config, event_bus)

    search_tree = SearchTree() if config.show_search_tree else None
    search_graph = SearchGraph() if config.show_state_graph else None

    avl_index = None
    if config.enable_avl_index:
        avl_index = AvlPositionIndex(on_operation=_avl_bridge(event_bus))

    return SearchComponents(
        strategy=strategy,
        event_bus=event_bus,
        metrics_collector=metrics_collector,
        transposition_table=transposition_table,
        search_tree=search_tree,
        search_graph=search_graph,
        avl_index=avl_index,
    )


def _build_python_or_hybrid_strategy(
    config: ExperimentConfig, event_bus: EventBus
) -> tuple[SearchStrategy, TranspositionTableInterface]:
    """PYTHON y HYBRID comparten el MISMO motor de busqueda Python (Minimax/AlphaBeta,
    evaluacion, move ordering, TT, instrumentacion); HYBRID solo le sustituye el
    tablero por NativeBoardAdapter (ver HybridSearchStrategy)."""
    evaluation_function = get_evaluator(config.evaluation_function_name)
    zobrist_hasher = ZobristHasher()
    transposition_table = _build_transposition_table(config, event_bus)
    move_ordering = _build_move_ordering(config)

    algorithm_cls = AlphaBetaSearch if config.enable_alpha_beta_pruning else MinimaxSearch
    raw_engine = algorithm_cls(
        evaluation_function=evaluation_function,
        move_ordering=move_ordering,
        transposition_table=transposition_table,
        zobrist_hasher=zobrist_hasher,
    )
    strategy: SearchStrategy = InstrumentedSearch(raw_engine, event_bus)
    if config.engine_backend is EngineBackend.HYBRID:
        strategy = HybridSearchStrategy(strategy, native_bridge.get_native_module())
    return strategy, transposition_table


def _build_cpp_strategy(
    config: ExperimentConfig, event_bus: EventBus
) -> tuple[SearchStrategy, TranspositionTableInterface]:
    """CPP no usa ninguno de los componentes Python: Minimax/AlphaBeta, evaluacion,
    move ordering y TT corren enteramente dentro de chess_engine_native.SearchEngine."""
    native_module = native_bridge.get_native_module()
    native_engine = NativeSearchStrategy(
        native_module,
        use_alpha_beta=config.enable_alpha_beta_pruning,
        use_transposition_table=config.enable_transposition_table and config.enable_zobrist_hashing,
        use_mvv_lva=config.enable_move_ordering and config.enable_mvv_lva,
        use_killer_moves=config.enable_move_ordering and config.enable_killer_moves,
        use_history_heuristic=config.enable_move_ordering and config.enable_history_heuristic,
        evaluator_name=config.evaluation_function_name,
    )
    strategy: SearchStrategy = InstrumentedSearch(native_engine, event_bus)
    # El modo CPP no usa la TranspositionTable Python (la suya vive dentro de
    # SearchEngine); se expone NullTranspositionTable para que SearchComponents
    # siga teniendo un valor valido y consistente para inspeccionar/exportar.
    return strategy, NullTranspositionTable()


def _build_transposition_table(config: ExperimentConfig, event_bus: EventBus) -> TranspositionTableInterface:
    if not (config.enable_transposition_table and config.enable_zobrist_hashing):
        return NullTranspositionTable()

    def tt_bridge(op: str, key: int) -> None:
        if op == "store":
            event_bus.publish(TranspositionTableStored(key=key))
        else:
            event_bus.publish(TranspositionTableProbed(key=key, hit=(op == "hit")))

    return TranspositionTable(on_operation=tt_bridge)


def _avl_bridge(event_bus: EventBus):
    def bridge(operation: str, key, comparisons: int, rotations: int) -> None:
        event_bus.publish(AvlOperationPerformed(operation=operation, comparisons=comparisons, rotations=rotations))

    return bridge


def _build_move_ordering(config: ExperimentConfig) -> MoveOrderingStrategy:
    if not config.enable_move_ordering:
        return NullMoveOrdering()
    strategies: list[MoveOrderingStrategy] = []
    if config.enable_mvv_lva:
        strategies.append(MvvLvaOrdering())
    if config.enable_killer_moves:
        strategies.append(KillerMovesOrdering())
    if config.enable_history_heuristic:
        strategies.append(HistoryHeuristicOrdering())
    if not strategies:
        return NullMoveOrdering()
    return CompositeMoveOrdering(strategies)
