"""GameController: unico lugar que traduce clics de BoardView en jugadas sobre
GameSession y dispara la busqueda de la IA. Emite senales Qt en vez de tocar widgets
directamente (asi BoardView/GameWindow deciden como pintarse) y son esas mismas
senales las que permiten llamar de forma segura desde el hilo worker de
SearchOrchestrator hacia el hilo de la UI (Qt encola automaticamente la entrega de una
senal cuando quien la emite esta en un hilo distinto al del receptor).
"""

from PyQt6.QtCore import QObject, pyqtSignal

from chess_ai_lab.algorithms.search_result import SearchResult
from chess_ai_lab.application.game_session import GameSession
from chess_ai_lab.application.search_orchestrator import SearchOrchestrator
from chess_ai_lab.domain.enums import PieceType
from chess_ai_lab.domain.move import Move


class GameController(QObject):
    board_changed = pyqtSignal()
    ai_thinking_started = pyqtSignal()
    ai_move_completed = pyqtSignal(object)  # SearchResult
    game_over = pyqtSignal(str)
    error_occurred = pyqtSignal(str)

    def __init__(self, session: GameSession) -> None:
        super().__init__()
        self.session = session
        self.orchestrator = SearchOrchestrator(session)
        self.selected_square: int | None = None

    def legal_targets_from(self, sq: int) -> frozenset[int]:
        return frozenset(
            m.to_square for m in self.session.legal_moves() if m.from_square == sq
        )

    def handle_square_clicked(self, sq: int) -> None:
        if self.session.is_game_over() or not self.session.is_human_turn() or self.orchestrator.is_running:
            return

        board = self.session.state.board
        clicked_piece = board.piece_at(sq)

        if self.selected_square is None:
            if clicked_piece is not None and clicked_piece.color is self.session.human_color:
                self.selected_square = sq
                self.board_changed.emit()
            return

        if sq == self.selected_square:
            self.selected_square = None
            self.board_changed.emit()
            return

        candidates = [
            m for m in self.session.legal_moves()
            if m.from_square == self.selected_square and m.to_square == sq
        ]
        if not candidates:
            if clicked_piece is not None and clicked_piece.color is self.session.human_color:
                self.selected_square = sq
            else:
                self.selected_square = None
            self.board_changed.emit()
            return

        move = self._resolve_promotion(candidates)
        self.selected_square = None
        self.session.play_human_move(move)
        self.board_changed.emit()
        self.advance_after_move()

    @staticmethod
    def _resolve_promotion(candidates: list[Move]) -> Move:
        if len(candidates) == 1:
            return candidates[0]
        # Varias candidatas == promocion; se autopromociona a Dama (simplificacion
        # deliberada de la demo, evita un dialogo modal adicional).
        return next(m for m in candidates if m.promotion_type is PieceType.QUEEN)

    def advance_after_move(self) -> None:
        if self.session.is_game_over():
            self.game_over.emit(self.session.result().name)
            return
        if not self.session.is_human_turn():
            self.ai_thinking_started.emit()
            self.orchestrator.request_ai_move_async(self._on_ai_move_done, self._on_ai_error)

    def _on_ai_move_done(self, result: SearchResult) -> None:
        self.ai_move_completed.emit(result)
        self.board_changed.emit()
        if self.session.is_game_over():
            self.game_over.emit(self.session.result().name)

    def _on_ai_error(self, exc: Exception) -> None:
        self.error_occurred.emit(str(exc))
