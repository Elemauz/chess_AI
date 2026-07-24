"""Reproduce el escenario real que causaba `RuntimeError: dictionary changed size
during iteration`: un hilo de busqueda produciendo eventos a alta velocidad (motor
C++) mientras otro hilo drena y LEE SearchTree/SearchGraph en un bucle ajustado,
simulando el QTimer de Analysis UI.

Con el modelo anterior (SearchTree/SearchGraph suscritos directamente al EventBus y
mutados desde el hilo de busqueda) esto era una condicion de carrera real. Con
AnalysisEventDispatcher, el hilo de busqueda NUNCA toca estas estructuras -- solo
encola eventos thread-safe -- asi que este test debe pasar de forma determinista,
no solo "la mayoria de las veces".
"""

import threading
import time

import pytest

from chess_ai_lab.algorithms import native as native_bridge
from chess_ai_lab.algorithms.engine_backend import EngineBackend
from chess_ai_lab.application.experiment_config import ExperimentConfig
from chess_ai_lab.application.search_strategy_builder import build_search_components
from chess_ai_lab.domain.game_state import GameState
from chess_ai_lab.instrumentation.analysis_event_dispatcher import AnalysisEventDispatcher


def _stress_concurrent_search_and_gui_polling(engine_backend, depth):
    config = ExperimentConfig(engine_backend=engine_backend, search_depth=depth)
    components = build_search_components(config)
    consumers = [components.metrics_collector]
    consumers.extend(
        c for c in (components.search_tree, components.search_graph, components.avl_index) if c is not None
    )
    dispatcher = AnalysisEventDispatcher(components.event_bus, consumers)

    errors: list[BaseException] = []
    search_done = threading.Event()

    def _run_search() -> None:
        try:
            components.strategy.find_best_move(GameState(), depth=depth)
        except BaseException as exc:  # noqa: BLE001 - capturamos para reportarlo en el hilo principal
            errors.append(exc)
        finally:
            search_done.set()

    def _poll_like_gui() -> None:
        # Simula exactamente lo que hace AnalysisWindow._refresh_all en cada tick de
        # QTimer, pero en un bucle MUY mas ajustado que 200ms a proposito, para
        # maximizar la superposicion con el hilo de busqueda.
        try:
            while not search_done.is_set():
                dispatcher.drain_and_dispatch()
                if components.search_tree is not None:
                    for node_id, node in components.search_tree.nodes.items():
                        assert node.node_id == node_id
                if components.search_graph is not None:
                    for state_hash, data in components.search_graph.graph.nodes(data=True):
                        list(components.search_graph.graph.successors(state_hash))
                time.sleep(0)  # cede el hilo, no introduce latencia real
        except BaseException as exc:  # noqa: BLE001
            errors.append(exc)

    search_thread = threading.Thread(target=_run_search, name="search")
    poll_thread = threading.Thread(target=_poll_like_gui, name="gui-poll")
    search_thread.start()
    poll_thread.start()
    search_thread.join(timeout=60)
    poll_thread.join(timeout=60)

    assert not errors, f"Excepciones durante busqueda concurrente + polling: {errors}"

    # Drenado final + verificacion de integridad estructural completa.
    dispatcher.drain_and_dispatch()
    tree = components.search_tree
    assert tree is not None and tree.root_id is not None
    for node in tree.nodes.values():
        if node.parent_id is not None:
            assert node.parent_id in tree.nodes
    for parent in tree.nodes.values():
        for child_id in parent.children:
            assert child_id in tree.nodes

    graph = components.search_graph
    assert graph is not None and graph.graph.number_of_nodes() > 0
    for source, target in graph.graph.edges():
        assert source in graph.graph and target in graph.graph


def test_python_engine_search_concurrent_with_gui_style_polling_is_safe():
    _stress_concurrent_search_and_gui_polling(EngineBackend.PYTHON, depth=3)


def test_cpp_engine_search_concurrent_with_gui_style_polling_is_safe():
    if not native_bridge.is_available():
        pytest.skip("motor nativo no compilado (ver native/README.md)")
    # Profundidad mayor: el motor nativo produce ordenes de magnitud mas eventos por
    # segundo que Python, exactamente la condicion que antes disparaba la carrera.
    _stress_concurrent_search_and_gui_polling(EngineBackend.CPP, depth=4)
