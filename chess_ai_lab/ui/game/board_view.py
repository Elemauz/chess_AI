"""BoardView: SOLO dibuja el tablero y emite clics. No conoce reglas de ajedrez ni
GameSession -- esa logica vive en game_controller.py. Cumple "UI sin logica".
"""

from PyQt6.QtCore import pyqtSignal
from PyQt6.QtGui import QFont
from PyQt6.QtWidgets import QGridLayout, QPushButton, QWidget

from chess_ai_lab.domain.board import Board
from chess_ai_lab.domain.piece import Piece
from chess_ai_lab.domain.squares import file_of, rank_of

_UNICODE_GLYPHS = {
    "K": "♔", "Q": "♕", "R": "♖", "B": "♗", "N": "♘", "P": "♙",
    "k": "♚", "q": "♛", "r": "♜", "b": "♝", "n": "♞", "p": "♟",
}

_LIGHT_SQUARE = "#f0d9b5"
_DARK_SQUARE = "#b58863"
_SELECTED = "#7fb3d5"
_LEGAL_TARGET = "#a9dfbf"


class BoardView(QWidget):
    square_clicked = pyqtSignal(int)

    def __init__(self, flipped: bool = False, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._flipped = flipped
        self._buttons: dict[int, QPushButton] = {}
        self._build_grid()

    def _build_grid(self) -> None:
        layout = QGridLayout(self)
        layout.setSpacing(0)
        font = QFont()
        font.setPointSize(28)
        for sq in range(64):
            button = QPushButton()
            button.setFixedSize(56, 56)
            button.setFont(font)
            button.clicked.connect(lambda _checked, s=sq: self.square_clicked.emit(s))
            self._buttons[sq] = button
            row, col = self._grid_position(sq)
            layout.addWidget(button, row, col)

    def _grid_position(self, sq: int) -> tuple[int, int]:
        file_index, rank_index = file_of(sq), rank_of(sq)
        row = rank_index if self._flipped else (7 - rank_index)
        col = (7 - file_index) if self._flipped else file_index
        return row, col

    def render(self, board: Board, selected: int | None = None, legal_targets: frozenset[int] = frozenset()) -> None:
        for sq in range(64):
            button = self._buttons[sq]
            piece: Piece | None = board.squares[sq]
            button.setText(_UNICODE_GLYPHS[piece.symbol] if piece else "")
            button.setStyleSheet(f"background-color: {self._color_for(sq, selected, legal_targets)}; border: none;")

    def _color_for(self, sq: int, selected: int | None, legal_targets: frozenset[int]) -> str:
        if sq == selected:
            return _SELECTED
        if sq in legal_targets:
            return _LEGAL_TARGET
        is_light = (file_of(sq) + rank_of(sq)) % 2 == 1
        return _LIGHT_SQUARE if is_light else _DARK_SQUARE
