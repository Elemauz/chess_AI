"""Composition root: el UNICO archivo que conoce las tres ventanas a la vez y las
conecta. Configuration UI produce un ExperimentConfig; a partir de el se crea la
GameSession (que ya construye internamente los SearchComponents) y se abren Game UI
y Analysis UI compartiendo esa misma sesion/EventBus.
"""

import sys

from PyQt6.QtWidgets import QApplication

from chess_ai_lab.application.experiment_config import ExperimentConfig
from chess_ai_lab.application.game_session import GameSession
from chess_ai_lab.ui.analysis.analysis_window import AnalysisWindow
from chess_ai_lab.ui.configuration.configuration_window import ConfigurationWindow
from chess_ai_lab.ui.game.game_window import GameWindow


class AppController:
    def __init__(self) -> None:
        self.configuration_window = ConfigurationWindow()
        self.configuration_window.start_requested.connect(self._on_start_requested)
        self.game_window: GameWindow | None = None
        self.analysis_window: AnalysisWindow | None = None

    def show(self) -> None:
        self.configuration_window.show()

    def _on_start_requested(self, config: ExperimentConfig) -> None:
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
