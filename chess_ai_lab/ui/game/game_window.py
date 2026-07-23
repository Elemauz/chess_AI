"""GameWindow: ventana INDEPENDIENTE dedicada solo a jugar. No muestra nada de
metricas/arbol/grafo -eso vive exclusivamente en Analysis UI-, solo el tablero y el
estado minimo de la partida."""

from PyQt6.QtWidgets import QLabel, QMainWindow, QVBoxLayout, QWidget

from chess_ai_lab.application.game_session import GameSession
from chess_ai_lab.domain.enums import Color
from chess_ai_lab.ui.game.board_view import BoardView
from chess_ai_lab.ui.game.game_controller import GameController


class GameWindow(QMainWindow):
    def __init__(self, session: GameSession) -> None:
        super().__init__()
        self.setWindowTitle("Chess AI Lab — Partida")
        self.controller = GameController(session)

        self.status_label = QLabel()
        self.board_view = BoardView(flipped=(session.human_color is Color.BLACK))

        central = QWidget()
        layout = QVBoxLayout(central)
        layout.addWidget(self.status_label)
        layout.addWidget(self.board_view)
        self.setCentralWidget(central)

        self.board_view.square_clicked.connect(self.controller.handle_square_clicked)
        self.controller.board_changed.connect(self._refresh)
        self.controller.ai_thinking_started.connect(lambda: self.status_label.setText("La IA esta pensando..."))
        self.controller.ai_move_completed.connect(lambda _result: self._refresh())
        self.controller.game_over.connect(self._on_game_over)
        self.controller.error_occurred.connect(lambda msg: self.status_label.setText(f"Error: {msg}"))

        self._refresh()
        self.controller.advance_after_move()  # si la IA abre la partida, que empiece a pensar

    def _refresh(self) -> None:
        legal_targets = frozenset()
        if self.controller.selected_square is not None:
            legal_targets = self.controller.legal_targets_from(self.controller.selected_square)
        self.board_view.render(
            self.controller.session.state.board, self.controller.selected_square, legal_targets
        )
        self._update_status_label()

    def _update_status_label(self) -> None:
        session = self.controller.session
        if session.is_game_over():
            return
        turn = "Blancas" if session.state.side_to_move is Color.WHITE else "Negras"
        check = " (Jaque)" if session.state.is_in_check() else ""
        self.status_label.setText(f"Turno: {turn}{check}")

    def _on_game_over(self, result_name: str) -> None:
        self.status_label.setText(f"Partida terminada: {result_name}")
