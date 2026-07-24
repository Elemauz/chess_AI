"""DTOs del resultado de un Benchmark: una fila por motor (Python/Hibrido/C++) sobre
la MISMA posicion y profundidad, mas el veredicto de si los tres coincidieron en la
jugada elegida."""

from dataclasses import dataclass

from chess_ai_lab.algorithms.engine_backend import EngineBackend


@dataclass(frozen=True, slots=True)
class BenchmarkRow:
    engine_backend: EngineBackend
    best_move_uci: str | None
    value: float
    depth: int
    nodes_visited: int
    nodes_evaluated: int
    nodes_pruned: int
    elapsed_seconds: float


@dataclass(frozen=True, slots=True)
class BenchmarkReport:
    rows: list[BenchmarkRow]
    moves_agree: bool

    def fastest(self) -> BenchmarkRow:
        return min(self.rows, key=lambda r: r.elapsed_seconds)

    def speedup_vs_python(self) -> dict[EngineBackend, float]:
        python_row = next(r for r in self.rows if r.engine_backend is EngineBackend.PYTHON)
        result = {}
        for row in self.rows:
            if row.elapsed_seconds > 0:
                result[row.engine_backend] = python_row.elapsed_seconds / row.elapsed_seconds
            else:
                result[row.engine_backend] = float("inf")
        return result
