"""GameSession: ciclo de vida de UNA partida completa.

Crea los SearchComponents (TT, move ordering, arbol/grafo/AVL, metricas) UNA sola vez
para toda la partida -no por jugada- porque Killer Moves, History Heuristic y la
Tabla de Transposicion solo son utiles si acumulan conocimiento entre jugadas
sucesivas de la IA.
"""

from dataclasses import dataclass, field

from chess_ai_lab.application.experiment_config import ExperimentConfig
from chess_ai_lab.application.search_strategy_builder import SearchComponents, build_search_components
from chess_ai_lab.domain.enums import Color, GameResult
from chess_ai_lab.domain.game_state import GameState
from chess_ai_lab.domain.move import Move
from chess_ai_lab.algorithms.search_result import SearchResult


@dataclass
class GameSession:
    config: ExperimentConfig
    state: GameState = field(default_factory=GameState)
    search: SearchComponents = field(init=False)

    def __post_init__(self) -> None:
        self.search = build_search_components(self.config)

    @property
    def human_color(self) -> Color:
        return self.config.player_color

    @property
    def ai_color(self) -> Color:
        return self.config.player_color.opposite

    def is_human_turn(self) -> bool:
        return self.state.side_to_move is self.human_color

    def is_game_over(self) -> bool:
        return self.state.is_game_over()

    def result(self) -> GameResult:
        return self.state.result()

    def legal_moves(self) -> list[Move]:
        return self.state.legal_moves()

    def play_human_move(self, move: Move) -> None:
        if self.state.side_to_move is not self.human_color:
            raise ValueError("No es el turno del jugador humano")
        self.state.play_move(move)

    def play_ai_move(self) -> SearchResult:
        if self.state.side_to_move is not self.ai_color:
            raise ValueError("No es el turno de la IA")
        result = self.search.strategy.find_best_move(self.state, self.config.search_depth)
        if result.best_move is not None:
            self.state.play_move(result.best_move)
        return result
