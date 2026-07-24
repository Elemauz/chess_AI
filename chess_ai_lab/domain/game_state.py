"""GameState: fachada de alto nivel sobre Board + RulesEngine para el resto del sistema.

Es lo unico que `application` y los algoritmos de busqueda deberian tocar directamente;
mantiene el historial de jugadas jugadas y el resultado cacheado de la partida.
"""

from dataclasses import dataclass, field

from chess_ai_lab.domain.board import Board
from chess_ai_lab.domain.board_protocol import BoardLike
from chess_ai_lab.domain.enums import Color, GameResult
from chess_ai_lab.domain.move import Move
from chess_ai_lab.domain.rules_engine import RulesEngine


@dataclass
class GameState:
    # El default sigue siendo el Board Python real; el tipo se declara como BoardLike
    # para que una busqueda Hybrid pueda construir un GameState "sombra" con
    # NativeBoardAdapter sin que esta clase (ni RulesEngine) necesiten saberlo.
    board: BoardLike = field(default_factory=Board)
    rules: RulesEngine = field(default_factory=RulesEngine)
    move_history: list[Move] = field(default_factory=list)

    @property
    def side_to_move(self) -> Color:
        return self.board.side_to_move

    def legal_moves(self) -> list[Move]:
        return self.rules.generate_legal_moves(self.board, self.side_to_move)

    def is_legal(self, move: Move) -> bool:
        return move in self.legal_moves()

    def play_move(self, move: Move) -> None:
        if not self.is_legal(move):
            raise ValueError(f"Jugada ilegal: {move.uci()}")
        self.board.make_move(move)
        self.move_history.append(move)

    def undo_last_move(self) -> None:
        raise NotImplementedError(
            "GameState no conserva UndoInfo; el deshacer de partida se hace "
            "reconstruyendo desde move_history si se necesita en la UI."
        )

    def result(self) -> GameResult:
        return self.rules.game_result(self.board, self.side_to_move)

    def is_game_over(self) -> bool:
        return self.result() is not GameResult.IN_PROGRESS

    def is_in_check(self) -> bool:
        return self.rules.is_in_check(self.board, self.side_to_move)

    def zobrist_seed_state(self) -> tuple:
        """Datos minimos que determinan un hash de posicion (usado por ZobristHasher)."""
        return (
            tuple(self.board.squares),
            self.side_to_move,
            self.board.castling_rights.as_tuple(),
            self.board.en_passant_square,
        )
