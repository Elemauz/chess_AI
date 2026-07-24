"""Modo Hibrido de punta a punta: mismo pipeline Python (algoritmo, instrumentacion,
eventos) pero con NativeBoardAdapter por debajo. Se salta si el motor nativo no esta
compilado."""

import pytest

from chess_ai_lab.algorithms import native as native_bridge
from chess_ai_lab.algorithms.engine_backend import EngineBackend
from chess_ai_lab.algorithms.native.hybrid_search_strategy import HybridSearchStrategy
from chess_ai_lab.application.experiment_config import ExperimentConfig
from chess_ai_lab.application.game_session import GameSession
from chess_ai_lab.application.search_strategy_builder import build_search_components
from chess_ai_lab.domain.game_state import GameState
from tests.conftest import drain_components

pytestmark = pytest.mark.skipif(
    not native_bridge.is_available(), reason="motor nativo no compilado (ver native/README.md)"
)


def test_builder_wires_hybrid_strategy_and_preserves_instrumentation():
    config = ExperimentConfig(
        engine_backend=EngineBackend.HYBRID,
        enable_transposition_table=False,  # determinismo: comparar solo contra el mismo config en Python
        enable_move_ordering=False,
        search_depth=2,
    )
    components = build_search_components(config)
    assert isinstance(components.strategy, HybridSearchStrategy)

    result = components.strategy.find_best_move(GameState(), depth=config.search_depth)
    drain_components(components)
    snapshot = components.metrics_collector.snapshot()

    assert result.best_move is not None
    assert snapshot.nodes_visited == result.nodes_visited
    assert snapshot.nodes_visited > 0
    assert snapshot.best_move_so_far == result.best_move


def test_hybrid_and_python_agree_on_value_same_config():
    common_kwargs = dict(enable_transposition_table=False, enable_move_ordering=False, search_depth=3)
    python_components = build_search_components(ExperimentConfig(engine_backend=EngineBackend.PYTHON, **common_kwargs))
    hybrid_components = build_search_components(ExperimentConfig(engine_backend=EngineBackend.HYBRID, **common_kwargs))

    python_result = python_components.strategy.find_best_move(GameState(), depth=3)
    hybrid_result = hybrid_components.strategy.find_best_move(GameState(), depth=3)

    assert python_result.value == hybrid_result.value
    assert python_result.nodes_visited == hybrid_result.nodes_visited


def test_hybrid_and_python_agree_at_depth_four_stressing_native_board_cache():
    # Profundidad 4 fuerza que la busqueda visite muchos nodos con el MISMO color a
    # mover en posiciones distintas (misma paridad de profundidad) -- exactamente el
    # escenario que expuso un bug real de cache en NativeBoardAdapter (invalidacion
    # solo por color, sin considerar la posicion). No reducir esta profundidad.
    common_kwargs = dict(enable_transposition_table=False, enable_move_ordering=False, search_depth=4)
    python_components = build_search_components(ExperimentConfig(engine_backend=EngineBackend.PYTHON, **common_kwargs))
    hybrid_components = build_search_components(ExperimentConfig(engine_backend=EngineBackend.HYBRID, **common_kwargs))

    python_result = python_components.strategy.find_best_move(GameState(), depth=4)
    hybrid_result = hybrid_components.strategy.find_best_move(GameState(), depth=4)

    assert python_result.value == hybrid_result.value
    assert python_result.nodes_visited == hybrid_result.nodes_visited
    assert python_result.best_move == hybrid_result.best_move


def test_game_session_plays_full_ai_move_in_hybrid_mode():
    config = ExperimentConfig(engine_backend=EngineBackend.HYBRID, search_depth=2)
    session = GameSession(config)
    legal = session.legal_moves()
    from chess_ai_lab.domain.squares import square_from_name
    e4 = next(m for m in legal if m.from_square == square_from_name("e2") and m.to_square == square_from_name("e4"))
    session.play_human_move(e4)
    result = session.play_ai_move()
    assert result.best_move is not None
    assert session.is_human_turn()
    assert len(session.state.move_history) == 2
