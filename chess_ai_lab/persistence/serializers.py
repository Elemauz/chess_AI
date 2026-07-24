"""(De)serializacion a JSON de lo unico que de verdad hace falta persistir:
ExperimentConfig y el historial de jugadas de una partida (como lista de UCI).

Las jugadas se guardan como texto UCI ("e2e4") en vez de serializar el dataclass Move
completo: para reconstruir una partida basta reproducirla desde el inicio emparejando
cada UCI contra los movimientos legales de RulesEngine, que ya es la fuente de verdad
de las reglas. Evita duplicar logica de (de)serializacion de Piece/MoveType/promocion.
"""

from dataclasses import asdict

from chess_ai_lab.algorithms.engine_backend import EngineBackend
from chess_ai_lab.application.experiment_config import ExperimentConfig
from chess_ai_lab.domain.enums import Color
from chess_ai_lab.domain.game_state import GameState
from chess_ai_lab.domain.move import Move


def config_to_dict(config: ExperimentConfig) -> dict:
    data = asdict(config)
    data["player_color"] = config.player_color.name
    data["engine_backend"] = config.engine_backend.value
    return data


def config_from_dict(data: dict) -> ExperimentConfig:
    data = dict(data)
    data["player_color"] = Color[data["player_color"]]
    data["engine_backend"] = EngineBackend(data.get("engine_backend", EngineBackend.PYTHON.value))
    return ExperimentConfig(**data)


def moves_to_uci(moves: list[Move]) -> list[str]:
    return [move.uci() for move in moves]


def replay_uci_moves(uci_moves: list[str]) -> GameState:
    state = GameState()
    for uci in uci_moves:
        legal = state.legal_moves()
        move = next((m for m in legal if m.uci() == uci), None)
        if move is None:
            raise ValueError(f"Jugada UCI ilegal o inconsistente con la posicion: {uci!r}")
        state.play_move(move)
    return state
