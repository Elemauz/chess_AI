"""ConfigRepository: guarda/carga presets de ExperimentConfig como JSON.

Repository pattern: oculta el formato de almacenamiento real (archivos JSON hoy) para
que `application`/`ui.configuration` puedan cambiarlo por una base de datos mas
adelante sin tocar quien los usa.
"""

import json
from pathlib import Path

from chess_ai_lab.application.experiment_config import ExperimentConfig
from chess_ai_lab.persistence.serializers import config_from_dict, config_to_dict

DEFAULT_BASE_DIR = Path.home() / ".chess_ai_lab" / "configs"


class ConfigRepository:
    def __init__(self, base_dir: Path | None = None) -> None:
        self._base_dir = base_dir or DEFAULT_BASE_DIR
        self._base_dir.mkdir(parents=True, exist_ok=True)

    def _path_for(self, name: str) -> Path:
        return self._base_dir / f"{name}.json"

    def save(self, name: str, config: ExperimentConfig) -> None:
        self._path_for(name).write_text(
            json.dumps(config_to_dict(config), indent=2, ensure_ascii=False), encoding="utf-8"
        )

    def load(self, name: str) -> ExperimentConfig:
        path = self._path_for(name)
        if not path.exists():
            raise FileNotFoundError(f"No existe una configuracion guardada llamada {name!r}")
        return config_from_dict(json.loads(path.read_text(encoding="utf-8")))

    def list_saved(self) -> list[str]:
        return sorted(p.stem for p in self._base_dir.glob("*.json"))

    def delete(self, name: str) -> None:
        path = self._path_for(name)
        if path.exists():
            path.unlink()
