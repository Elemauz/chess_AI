"""Contrato Strategy para heuristicas de evaluacion.

Convencion: el valor devuelto es siempre desde la perspectiva de las blancas
(positivo favorece a blancas, negativo a negras). Minimax maximiza para blancas y
minimiza para negras usando ese mismo valor, sin necesidad de negarlo por color
(a diferencia de la convencion "negamax").
"""

from abc import ABC, abstractmethod

from chess_ai_lab.domain.game_state import GameState


class EvaluationFunction(ABC):
    name: str = "evaluation"

    @abstractmethod
    def evaluate(self, state: GameState) -> float: ...
