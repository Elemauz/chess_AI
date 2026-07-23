"""Contrato Strategy para un algoritmo de busqueda de la mejor jugada."""

from abc import ABC, abstractmethod

from chess_ai_lab.algorithms.search_result import SearchResult
from chess_ai_lab.domain.game_state import GameState


class SearchStrategy(ABC):
    name: str = "search_strategy"

    @abstractmethod
    def find_best_move(self, state: GameState, depth: int) -> SearchResult: ...
