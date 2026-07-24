import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest

from chess_ai_lab.algorithms import native as native_bridge
from chess_ai_lab.algorithms.engine_backend import EngineBackend
from chess_ai_lab.application.experiment_config import ExperimentConfig
from chess_ai_lab.domain.board import Board
from chess_ai_lab.domain.board_protocol import BoardLike
from chess_ai_lab.persistence.serializers import config_from_dict, config_to_dict


def test_board_satisfies_board_like_protocol():
    assert isinstance(Board(), BoardLike)


def test_default_engine_backend_is_python():
    assert ExperimentConfig().engine_backend is EngineBackend.PYTHON


def test_engine_backend_roundtrips_through_serializer():
    config = ExperimentConfig(engine_backend=EngineBackend.HYBRID)
    restored = config_from_dict(config_to_dict(config))
    assert restored.engine_backend is EngineBackend.HYBRID
    assert restored == config


def test_config_from_dict_defaults_engine_backend_when_missing_key():
    config = ExperimentConfig()
    data = config_to_dict(config)
    del data["engine_backend"]  # simula un JSON guardado antes de esta funcionalidad
    restored = config_from_dict(data)
    assert restored.engine_backend is EngineBackend.PYTHON


def test_native_bridge_reports_unavailable_when_not_compiled():
    # En este entorno el modulo nativo aun no esta compilado (Fase 2 pendiente).
    if native_bridge.is_available():
        pytest.skip("El modulo nativo ya esta compilado en este entorno")
    assert native_bridge.is_available() is False
    with pytest.raises(RuntimeError):
        native_bridge.get_native_module()


def test_configuration_window_disables_native_backends_when_unavailable():
    pytest.importorskip("PyQt6")
    from PyQt6.QtWidgets import QApplication

    from chess_ai_lab.algorithms.engine_backend import EngineBackend
    from chess_ai_lab.ui.configuration.configuration_window import ConfigurationWindow

    _app = QApplication.instance() or QApplication([])
    window = ConfigurationWindow()

    assert window.selected_engine_backend() is EngineBackend.PYTHON

    native_ok = native_bridge.is_available()
    model = window.engine_backend_combo.model()
    for row in range(model.rowCount()):
        item = model.item(row)
        backend = item.data()
        if backend in (EngineBackend.CPP, EngineBackend.HYBRID, EngineBackend.BENCHMARK):
            assert item.isEnabled() is native_ok
