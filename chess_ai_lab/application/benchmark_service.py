"""BenchmarkService: ejecuta la MISMA posicion/profundidad/configuracion de
algoritmo con los tres motores (Python, Hibrido, C++) y produce un BenchmarkReport
comparativo. Pensado para la sustentacion: responde "cuanto se gana con C++ y con
que exactitud coinciden los tres" sin tener que abrir Game UI ni jugar una partida.

No usa GameSession (que esta pensada para UNA partida interactiva con un solo motor)
-- aqui se construye un SearchComponents desatado por cada motor, todos sobre una
posicion nueva e independiente, para que ninguno pueda influir en el siguiente.
"""

from dataclasses import replace

from chess_ai_lab.algorithms.engine_backend import EngineBackend
from chess_ai_lab.application.benchmark_report import BenchmarkReport, BenchmarkRow
from chess_ai_lab.application.experiment_config import ExperimentConfig
from chess_ai_lab.application.search_strategy_builder import build_search_components
from chess_ai_lab.domain.game_state import GameState

_BENCHMARK_ENGINES = (EngineBackend.PYTHON, EngineBackend.HYBRID, EngineBackend.CPP)


class BenchmarkService:
    def run(self, base_config: ExperimentConfig, position_factory=GameState) -> BenchmarkReport:
        rows: list[BenchmarkRow] = []
        for backend in _BENCHMARK_ENGINES:
            config = replace(base_config, engine_backend=backend)
            components = build_search_components(config)
            state = position_factory()
            result = components.strategy.find_best_move(state, config.search_depth)
            rows.append(
                BenchmarkRow(
                    engine_backend=backend,
                    best_move_uci=result.best_move.uci() if result.best_move else None,
                    value=result.value,
                    depth=result.depth,
                    nodes_visited=result.nodes_visited,
                    nodes_evaluated=result.nodes_evaluated,
                    nodes_pruned=result.nodes_pruned,
                    elapsed_seconds=result.elapsed_seconds,
                )
            )
        moves_agree = len({row.best_move_uci for row in rows}) <= 1
        return BenchmarkReport(rows=rows, moves_agree=moves_agree)
