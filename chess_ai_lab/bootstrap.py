"""Composition root: el UNICO archivo que conoce todas las ventanas a la vez y las
conecta. Configuration UI produce un ExperimentConfig; segun `config.engine_backend`
se abren Game UI + Analysis UI (Python/C++/Hibrido, comparten GameSession/EventBus)
o, si es BENCHMARK, la ventana comparativa en su lugar (no hay partida que jugar).
Este es el UNICO condicional de "que ventanas mostrar" de todo el proyecto; la
seleccion de MOTOR en si ya la resolvio search_strategy_builder.py antes de llegar aqui.
"""

import sys

from PyQt6.QtWidgets import QApplication

from chess_ai_lab.algorithms.engine_backend import EngineBackend
from chess_ai_lab.application.experiment_config import ExperimentConfig
from chess_ai_lab.application.game_session import GameSession
from chess_ai_lab.ui.analysis.analysis_window import AnalysisWindow
from chess_ai_lab.ui.analysis.benchmark_panel import BenchmarkWindow
from chess_ai_lab.ui.configuration.configuration_window import ConfigurationWindow
from chess_ai_lab.ui.game.game_window import GameWindow


class AppController:
    def __init__(self) -> None:
        self.configuration_window = ConfigurationWindow()
        self.configuration_window.start_requested.connect(self._on_start_requested)
        self.game_window: GameWindow | None = None
        self.analysis_window: AnalysisWindow | None = None
        self.benchmark_window: BenchmarkWindow | None = None

    def show(self) -> None:
        self.configuration_window.show()

    def _on_start_requested(self, config: ExperimentConfig) -> None:
        if config.engine_backend is EngineBackend.BENCHMARK:
            self.benchmark_window = BenchmarkWindow(config)
            self.benchmark_window.show()
            self.configuration_window.close()
            return

        session = GameSession(config)
        self.game_window = GameWindow(session)
        self.analysis_window = AnalysisWindow(session.search, config.animation_speed)
        self.game_window.show()
        self.analysis_window.show()
        self.configuration_window.close()


def main() -> None:
    app = QApplication(sys.argv)
    controller = AppController()
    controller.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
