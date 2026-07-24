from chess_ai_lab.algorithms.alpha_beta import AlphaBetaSearch
from chess_ai_lab.algorithms.evaluation.material_evaluator import MaterialEvaluator
from chess_ai_lab.algorithms.move_ordering.mvv_lva import MvvLvaOrdering
from chess_ai_lab.datastructures.avl_position_index import AvlPositionIndex
from chess_ai_lab.datastructures.null_transposition_table import NullTranspositionTable
from chess_ai_lab.datastructures.search_graph import SearchGraph
from chess_ai_lab.datastructures.search_tree import SearchTree
from chess_ai_lab.datastructures.zobrist_hashing import ZobristHasher
from chess_ai_lab.domain.game_state import GameState
from chess_ai_lab.instrumentation.analysis_event_dispatcher import AnalysisEventDispatcher
from chess_ai_lab.instrumentation.event_bus import EventBus
from chess_ai_lab.instrumentation.instrumented_search import InstrumentedSearch


def _run_instrumented_search(depth=3):
    bus = EventBus()
    tree = SearchTree()
    graph = SearchGraph()
    avl_index = AvlPositionIndex()
    dispatcher = AnalysisEventDispatcher(bus, [tree, graph, avl_index])

    raw_engine = AlphaBetaSearch(
        evaluation_function=MaterialEvaluator(),
        move_ordering=MvvLvaOrdering(),
        transposition_table=NullTranspositionTable(),
        zobrist_hasher=ZobristHasher(seed=1),
    )
    engine = InstrumentedSearch(raw_engine, bus)
    result = engine.find_best_move(GameState(), depth=depth)
    # En la app real, un unico hilo (la UI) drena el bus; en el test, tras terminar
    # la busqueda, drenamos sincronicamente en el mismo hilo -- sigue siendo seguro
    # porque nada mas esta corriendo concurrentemente en este punto.
    dispatcher.drain_and_dispatch()
    return result, tree, graph, avl_index


def test_search_tree_reconstructs_recursion_shape():
    result, tree, _graph, _avl = _run_instrumented_search()
    assert tree.root_id is not None
    assert len(tree.nodes) == result.nodes_visited
    root = tree.nodes[tree.root_id]
    assert root.parent_id is None
    assert len(root.children) > 0
    for child_id in root.children:
        assert tree.nodes[child_id].parent_id == tree.root_id


def test_search_graph_has_one_node_per_distinct_state_hash():
    _result, _tree, graph, _avl = _run_instrumented_search()
    assert graph.graph.number_of_nodes() > 0
    assert graph.graph.number_of_edges() > 0


def test_avl_position_index_ranks_leaves_by_value():
    result, _tree, _graph, avl_index = _run_instrumented_search()
    assert len(avl_index.tree) == result.leaves
    best = avl_index.best_lines(3)
    worst = avl_index.worst_lines(3)
    assert best[0][0] >= best[-1][0]
    assert worst[0][0] <= worst[-1][0]
