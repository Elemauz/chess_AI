"""Composite: combina varias EvaluationFunction con pesos configurables.

Permite anadir nuevas heuristicas (ej. seguridad del rey, movilidad) sin modificar
el algoritmo de busqueda: basta registrar una nueva EvaluationFunction y darle peso.
"""

from chess_ai_lab.algorithms.evaluation.evaluation_function import EvaluationFunction
from chess_ai_lab.domain.game_state import GameState


class CompositeEvaluator(EvaluationFunction):
    name = "composite"

    def __init__(self, components: list[tuple[EvaluationFunction, float]]) -> None:
        self._components = components

    def evaluate(self, state: GameState) -> float:
        return sum(evaluator.evaluate(state) * weight for evaluator, weight in self._components)
