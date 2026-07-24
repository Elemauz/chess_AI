import pytest

from chess_ai_lab.algorithms import native as native_bridge
from chess_ai_lab.algorithms.engine_backend import EngineBackend
from chess_ai_lab.application.benchmark_service import BenchmarkService
from chess_ai_lab.application.experiment_config import ExperimentConfig

pytestmark = pytest.mark.skipif(
    not native_bridge.is_available(), reason="motor nativo no compilado (ver native/README.md)"
)


def test_benchmark_runs_all_three_engines_and_agrees_on_move():
    config = ExperimentConfig(
        search_depth=3, enable_transposition_table=False, enable_move_ordering=False
    )
    report = BenchmarkService().run(config)

    assert len(report.rows) == 3
    backends = {row.engine_backend for row in report.rows}
    assert backends == {EngineBackend.PYTHON, EngineBackend.HYBRID, EngineBackend.CPP}

    for row in report.rows:
        assert row.best_move_uci is not None
        assert row.nodes_visited > 0
        assert row.elapsed_seconds >= 0

    values = {row.value for row in report.rows}
    assert len(values) == 1  # mismos toggles -> mismo valor en los tres motores
    assert report.moves_agree is True


def test_benchmark_report_speedup_and_fastest():
    config = ExperimentConfig(search_depth=3, enable_transposition_table=False, enable_move_ordering=False)
    report = BenchmarkService().run(config)

    speedups = report.speedup_vs_python()
    assert speedups[EngineBackend.PYTHON] == pytest.approx(1.0)
    assert all(v > 0 for v in speedups.values())

    fastest = report.fastest()
    assert fastest.engine_backend in (EngineBackend.PYTHON, EngineBackend.HYBRID, EngineBackend.CPP)
