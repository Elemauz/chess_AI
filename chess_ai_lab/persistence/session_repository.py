"""SessionRepository: guarda partidas completas (config + jugadas + resultado) para
poder reproducirlas despues en la Analysis UI o compararlas entre si."""

import json
from dataclasses import dataclass, field
from pathlib import Path

from chess_ai_lab.application.experiment_config import ExperimentConfig
from chess_ai_lab.domain.enums import GameResult
from chess_ai_lab.persistence.serializers import config_from_dict, config_to_dict

DEFAULT_BASE_DIR = Path.home() / ".chess_ai_lab" / "sessions"


@dataclass(slots=True)
class SessionRecord:
    label: str
    config: ExperimentConfig
    uci_moves: list[str]
    result: str  # GameResult.name
    total_elapsed_seconds: float
    total_nodes_visited: int
    metadata: dict = field(default_factory=dict)


class SessionRepository:
    def __init__(self, base_dir: Path | None = None) -> None:
        self._base_dir = base_dir or DEFAULT_BASE_DIR
        self._base_dir.mkdir(parents=True, exist_ok=True)

    def _path_for(self, label: str) -> Path:
        return self._base_dir / f"{label}.json"

    def save(self, record: SessionRecord) -> None:
        data = {
            "label": record.label,
            "config": config_to_dict(record.config),
            "uci_moves": record.uci_moves,
            "result": record.result,
            "total_elapsed_seconds": record.total_elapsed_seconds,
            "total_nodes_visited": record.total_nodes_visited,
            "metadata": record.metadata,
        }
        self._path_for(record.label).write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")

    def load(self, label: str) -> SessionRecord:
        path = self._path_for(label)
        if not path.exists():
            raise FileNotFoundError(f"No existe una partida guardada llamada {label!r}")
        data = json.loads(path.read_text(encoding="utf-8"))
        return SessionRecord(
            label=data["label"],
            config=config_from_dict(data["config"]),
            uci_moves=data["uci_moves"],
            result=data["result"],
            total_elapsed_seconds=data["total_elapsed_seconds"],
            total_nodes_visited=data["total_nodes_visited"],
            metadata=data.get("metadata", {}),
        )

    def list_saved(self) -> list[str]:
        return sorted(p.stem for p in self._base_dir.glob("*.json"))

    @staticmethod
    def result_name(result: GameResult) -> str:
        return result.name
