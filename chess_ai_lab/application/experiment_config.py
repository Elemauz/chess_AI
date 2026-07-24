"""ExperimentConfig: unico DTO que produce la Configuration UI y que consume
`search_strategy_builder` para ensamblar el pipeline de busqueda. Es el punto de
extension central: cada nueva tecnica (heuristica, criterio de orden, estructura)
deberia poder activarse agregando un campo aqui, sin tocar la UI ni el algoritmo.

Nota sobre Zobrist: el hash se calcula SIEMPRE internamente (es necesario para que
SearchGraph identifique estados y para indexar en el AVL), incluso si el usuario
desactiva `enable_zobrist_hashing`. Ese toggle solo determina si la Tabla de
Transposicion -que si depende explicitamente de el- puede activarse; es la forma mas
simple de exponer el concepto en la UI sin bifurcar la logica interna de graficado.
"""

from dataclasses import dataclass, field

from chess_ai_lab.algorithms.engine_backend import EngineBackend
from chess_ai_lab.domain.enums import Color


@dataclass(slots=True)
class ExperimentConfig:
    # Motor de IA: Python / C++ / Hibrido / Benchmark (ver engine_backend.py).
    # BENCHMARK no inicia una partida: bootstrap.py abre el panel comparativo en su lugar.
    engine_backend: EngineBackend = EngineBackend.PYTHON

    # Algoritmo
    enable_alpha_beta_pruning: bool = True  # False = Minimax puro (sin poda)
    search_depth: int = 3

    # Estructuras de optimizacion
    enable_transposition_table: bool = True
    enable_zobrist_hashing: bool = True
    enable_avl_index: bool = True

    # Move ordering
    enable_move_ordering: bool = True
    enable_mvv_lva: bool = True
    enable_killer_moves: bool = True
    enable_history_heuristic: bool = True

    # Visualizacion (Analysis UI)
    show_search_tree: bool = True
    show_state_graph: bool = True

    # Partida
    evaluation_function_name: str = "material_positional"
    player_color: Color = Color.WHITE
    difficulty: str = "intermediate"
    animation_speed: float = 1.0  # 0 = instantaneo, 1 = normal, >1 = mas lento

    experiment_label: str = field(default="experimento")
