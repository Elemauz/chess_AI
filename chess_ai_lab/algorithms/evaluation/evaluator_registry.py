"""Registro de heuristicas disponibles para la Configuration UI (patron Registry).

Anadir una heuristica nueva no requiere tocar la UI ni el builder de busqueda: basta
registrarla aqui bajo un nombre.
"""

from chess_ai_lab.algorithms.evaluation.composite_evaluator import CompositeEvaluator
from chess_ai_lab.algorithms.evaluation.evaluation_function import EvaluationFunction
from chess_ai_lab.algorithms.evaluation.material_evaluator import MaterialEvaluator
from chess_ai_lab.algorithms.evaluation.positional_evaluator import PositionalEvaluator

_MATERIAL = MaterialEvaluator()
_POSITIONAL = PositionalEvaluator()

_REGISTRY: dict[str, EvaluationFunction] = {
    "material": _MATERIAL,
    "positional": _POSITIONAL,
    "material_positional": CompositeEvaluator([(_MATERIAL, 1.0), (_POSITIONAL, 1.0)]),
}


def available_evaluators() -> list[str]:
    return list(_REGISTRY.keys())


def get_evaluator(name: str) -> EvaluationFunction:
    try:
        return _REGISTRY[name]
    except KeyError as exc:
        raise ValueError(f"Heuristica desconocida: {name!r}. Disponibles: {available_evaluators()}") from exc


def register_evaluator(name: str, evaluator: EvaluationFunction) -> None:
    _REGISTRY[name] = evaluator
