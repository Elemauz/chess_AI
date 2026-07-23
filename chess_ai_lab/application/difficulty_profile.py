"""DifficultyProfile: traduce un nivel de dificultad elegido en la Configuration UI a
parametros concretos de busqueda. Anadir un nivel nuevo es agregar una entrada aqui."""

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class DifficultyProfile:
    label: str
    search_depth: int
    description: str


_PROFILES: dict[str, DifficultyProfile] = {
    "beginner": DifficultyProfile("Principiante", 2, "Busqueda superficial, ideal para ver el arbol completo"),
    "intermediate": DifficultyProfile("Intermedio", 3, "Balance entre fuerza de juego y velocidad"),
    "advanced": DifficultyProfile("Avanzado", 4, "Requiere poda y move ordering para responder rapido"),
    "expert": DifficultyProfile("Experto", 5, "Solo practico con Alpha-Beta + TT + Move Ordering"),
}


def available_difficulties() -> list[str]:
    return list(_PROFILES.keys())


def get_difficulty_profile(name: str) -> DifficultyProfile:
    try:
        return _PROFILES[name]
    except KeyError as exc:
        raise ValueError(f"Dificultad desconocida: {name!r}. Disponibles: {available_difficulties()}") from exc
