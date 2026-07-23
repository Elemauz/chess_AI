"""Smoke test end-to-end de las tres ventanas (headless, plataforma Qt 'offscreen').
No valida pixeles ni layout, solo que Configuration -> Game -> Analysis se conectan
correctamente y que una partida real avanza (incluida la jugada de la IA en su hilo
worker) sin excepciones."""

import os
import time

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest

pytest.importorskip("PyQt6")

from PyQt6.QtWidgets import QApplication

from chess_ai_lab.application.game_session import GameSession
from chess_ai_lab.domain.enums import Color
from chess_ai_lab.domain.squares import square_from_name
from chess_ai_lab.ui.analysis.analysis_window import AnalysisWindow
from chess_ai_lab.ui.configuration.configuration_window import ConfigurationWindow
from chess_ai_lab.ui.game.game_window import GameWindow


@pytest.fixture(scope="module")
def qapp():
    app = QApplication.instance() or QApplication([])
    yield app


def test_configuration_window_builds_expected_default_config(qapp):
    window = ConfigurationWindow()
    config = window.build_config()
    assert config.enable_alpha_beta_pruning is True
    assert config.search_depth >= 1
    assert config.evaluation_function_name in {"material", "positional", "material_positional"}


def test_full_flow_configuration_game_analysis(qapp):
    window = ConfigurationWindow()
    config = window.build_config()
    config.search_depth = 2
    config.player_color = Color.WHITE

    session = GameSession(config)
    game_window = GameWindow(session)
    analysis_window = AnalysisWindow(session.search, config.animation_speed)

    e2, e4 = square_from_name("e2"), square_from_name("e4")
    game_window.controller.handle_square_clicked(e2)
    assert game_window.controller.selected_square == e2
    game_window.controller.handle_square_clicked(e4)
    assert game_window.controller.selected_square is None

    deadline = time.time() + 30
    while game_window.controller.orchestrator.is_running and time.time() < deadline:
        qapp.processEvents()
        time.sleep(0.02)
    qapp.processEvents()

    assert len(session.state.move_history) == 2
    assert session.is_human_turn()

    analysis_window._refresh_all()
    snapshot = session.search.metrics_collector.snapshot()
    assert snapshot.nodes_visited > 0
    assert snapshot.best_move_so_far is not None
