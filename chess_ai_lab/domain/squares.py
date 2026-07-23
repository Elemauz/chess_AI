"""Utilidades de coordenadas. Un escaque se representa como int 0..63 (0 = a1, 63 = h8)."""

FILES = "abcdefgh"
RANKS = "12345678"


def square(file_index: int, rank_index: int) -> int:
    return rank_index * 8 + file_index


def file_of(sq: int) -> int:
    return sq % 8


def rank_of(sq: int) -> int:
    return sq // 8


def in_bounds(file_index: int, rank_index: int) -> bool:
    return 0 <= file_index < 8 and 0 <= rank_index < 8


def square_name(sq: int) -> str:
    return f"{FILES[file_of(sq)]}{RANKS[rank_of(sq)]}"


def square_from_name(name: str) -> int:
    return square(FILES.index(name[0]), RANKS.index(name[1]))
