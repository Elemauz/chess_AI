import os
import time

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest

pytest.importorskip("PyQt6")

from chess_ai_lab.algorithms import native as native_bridge

pytestmark = pytest.mark.skipif(
    not native_bridge.is_available(), reason="motor nativo no compilado (ver native/README.md)"
)


@pytest.fixture(scope="module")
def qapp():
    from PyQt6.QtWidgets import QApplication

    app = QApplication.instance() or QApplication([])
    yield app


def test_benchmark_window_runs_and_populates_table(qapp):
    from chess_ai_lab.application.experiment_config import ExperimentConfig
    from chess_ai_lab.ui.analysis.benchmark_panel import BenchmarkWindow

    config = ExperimentConfig(search_depth=2)
    window = BenchmarkWindow(config)
    window._run_benchmark()

    deadline = time.time() + 30
    while window.table.rowCount() == 0 and time.time() < deadline:
        qapp.processEvents()
        time.sleep(0.02)
    qapp.processEvents()

    assert window.table.rowCount() == 3
    assert window.agreement_label.text() != ""
    assert window.run_button.isEnabled()


def test_bootstrap_routes_benchmark_backend_to_benchmark_window(qapp):
    from chess_ai_lab.algorithms.engine_backend import EngineBackend
    from chess_ai_lab.application.experiment_config import ExperimentConfig
    from chess_ai_lab.bootstrap import AppController

    controller = AppController()
    controller._on_start_requested(ExperimentConfig(engine_backend=EngineBackend.BENCHMARK, search_depth=2))

    assert controller.benchmark_window is not None
    assert controller.game_window is None
    assert controller.analysis_window is None
