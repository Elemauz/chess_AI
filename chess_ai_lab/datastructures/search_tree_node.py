"""Nodo del arbol de busqueda (recursion pura), usado solo para visualizacion."""

from dataclasses import dataclass, field

from chess_ai_lab.domain.move import Move


@dataclass(slots=True)
class SearchTreeNode:
    node_id: int
    parent_id: int | None
    depth: int
    move: Move | None  # jugada que llevo del padre a este nodo (None en la raiz)
    alpha: float = float("-inf")
    beta: float = float("inf")
    value: float | None = None
    is_leaf: bool = False
    pruned_siblings: int = 0
    children: list[int] = field(default_factory=list)
