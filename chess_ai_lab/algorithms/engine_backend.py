"""EngineBackend: las cuatro variantes de motor que puede elegir la Configuration UI.

Esta es la UNICA enumeracion que la GUI conoce; no sabe nada de NativeBoardAdapter,
NativeSearchStrategy ni del modulo compilado -- solo pasa un EngineBackend dentro de
ExperimentConfig, y search_strategy_builder.py es el UNICO lugar que lo traduce a
objetos concretos (Factory).
"""

from enum import Enum


class EngineBackend(Enum):
    PYTHON = "python"     # Board + Minimax/AlphaBeta 100% Python (comportamiento actual, sin cambios)
    CPP = "cpp"           # Motor 100% nativo (board + busqueda + eval + ordering + TT en C++)
    HYBRID = "hybrid"      # Minimax/AlphaBeta/Eval/Ordering/TT en Python + Board/movegen/legalidad en C++
    BENCHMARK = "benchmark"  # No juega: corre PYTHON+HYBRID+CPP sobre la misma posicion y compara

    @property
    def label_es(self) -> str:
        return {
            EngineBackend.PYTHON: "Python",
            EngineBackend.CPP: "C++",
            EngineBackend.HYBRID: "Híbrido",
            EngineBackend.BENCHMARK: "Benchmark",
        }[self]

    @classmethod
    def from_label_es(cls, label: str) -> "EngineBackend":
        for backend in cls:
            if backend.label_es == label:
                return backend
        raise ValueError(f"Etiqueta de motor desconocida: {label!r}")
