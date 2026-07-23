"""Arbol AVL generico: insert/search/delete/rank en O(log n) garantizado.

Se usa como indice ORDENADO de posiciones/estadisticas evaluadas por la busqueda
(ranking de mejores lineas, consultas de rango), complementando -no sustituyendo- a la
Tabla de Transposicion (hash, O(1) amortizado para lookup exacto por clave Zobrist).

Justificacion de la complejidad: el Move Ordering (MVV-LVA, killer moves, history
heuristic) sesga el orden de llegada de las claves hacia un orden casi ordenado por
score. Un BST simple degenera a O(n) por insercion bajo ese patron (caso patologico
tipo lista enlazada). El AVL garantiza altura O(log n) en el PEOR caso mediante
rotaciones, sin importar el orden de insercion, lo que se puede verificar de forma
empirica contando rotaciones (ver `on_operation`).

No depende de `instrumentation`: expone un callback opcional `on_operation` (Observer)
que la capa de instrumentacion puede conectar a su EventBus sin que este modulo la
conozca (inversion de dependencias).
"""

from collections.abc import Callable
from dataclasses import dataclass
from typing import Generic, TypeVar

K = TypeVar("K")
V = TypeVar("V")

OperationCallback = Callable[[str, K, int, int], None]  # (op, key, comparisons, rotations)


@dataclass
class _AVLNode(Generic[K, V]):
    key: K
    value: V
    height: int = 1
    size: int = 1
    left: "_AVLNode[K, V] | None" = None
    right: "_AVLNode[K, V] | None" = None


class AVLTree(Generic[K, V]):
    def __init__(self, on_operation: OperationCallback | None = None) -> None:
        self._root: _AVLNode[K, V] | None = None
        self._size = 0
        self._on_operation = on_operation
        self.total_rotations = 0
        self.total_comparisons = 0

    def __len__(self) -> int:
        return self._size

    @property
    def height(self) -> int:
        return self._height(self._root)

    # ------------------------------------------------------------------ public API
    def insert(self, key: K, value: V) -> None:
        counters = {"comparisons": 0, "rotations": 0}
        self._root = self._insert(self._root, key, value, counters)
        self._report("insert", key, counters)

    def search(self, key: K) -> V | None:
        node = self._root
        comparisons = 0
        while node is not None:
            comparisons += 1
            if key == node.key:
                self._report("search", key, {"comparisons": comparisons, "rotations": 0})
                return node.value
            node = node.left if key < node.key else node.right
        self._report("search", key, {"comparisons": comparisons, "rotations": 0})
        return None

    def delete(self, key: K) -> bool:
        counters = {"comparisons": 0, "rotations": 0, "deleted": False}
        self._root = self._delete(self._root, key, counters)
        self._report("delete", key, counters)
        return counters["deleted"]

    def rank(self, key: K) -> int:
        """Cuenta cuantas claves almacenadas son estrictamente menores que `key`. O(log n)."""
        node = self._root
        count = 0
        while node is not None:
            if key <= node.key:
                node = node.left
            else:
                count += self._size_of(node.left) + 1
                node = node.right
        return count

    def select(self, index: int) -> tuple[K, V] | None:
        """Devuelve la clave/valor de rango `index` (0-based, orden ascendente). O(log n)."""
        node = self._root
        while node is not None:
            left_size = self._size_of(node.left)
            if index < left_size:
                node = node.left
            elif index == left_size:
                return (node.key, node.value)
            else:
                index -= left_size + 1
                node = node.right
        return None

    def in_order(self) -> list[tuple[K, V]]:
        result: list[tuple[K, V]] = []
        self._in_order(self._root, result)
        return result

    def best_k(self, k: int, reverse: bool = True) -> list[tuple[K, V]]:
        ordered = self.in_order()
        return list(reversed(ordered))[:k] if reverse else ordered[:k]

    # ------------------------------------------------------------------ internals
    def _report(self, op: str, key: K, counters: dict) -> None:
        self.total_comparisons += counters.get("comparisons", 0)
        self.total_rotations += counters.get("rotations", 0)
        if self._on_operation is not None:
            self._on_operation(op, key, counters.get("comparisons", 0), counters.get("rotations", 0))

    @staticmethod
    def _height(node: _AVLNode | None) -> int:
        return node.height if node else 0

    @classmethod
    def _balance_factor(cls, node: _AVLNode) -> int:
        return cls._height(node.left) - cls._height(node.right)

    @classmethod
    def _update_metadata(cls, node: _AVLNode) -> None:
        node.height = 1 + max(cls._height(node.left), cls._height(node.right))
        node.size = 1 + cls._size_of(node.left) + cls._size_of(node.right)

    @staticmethod
    def _size_of(node: _AVLNode | None) -> int:
        return node.size if node else 0

    @staticmethod
    def _rotate_left(node: _AVLNode) -> _AVLNode:
        new_root = node.right
        node.right = new_root.left
        new_root.left = node
        AVLTree._update_metadata(node)
        AVLTree._update_metadata(new_root)
        return new_root

    @staticmethod
    def _rotate_right(node: _AVLNode) -> _AVLNode:
        new_root = node.left
        node.left = new_root.right
        new_root.right = node
        AVLTree._update_metadata(node)
        AVLTree._update_metadata(new_root)
        return new_root

    def _rebalance(self, node: _AVLNode, counters: dict) -> _AVLNode:
        self._update_metadata(node)
        balance = self._balance_factor(node)
        if balance > 1:
            if self._balance_factor(node.left) < 0:
                counters["rotations"] += 1
                node.left = self._rotate_left(node.left)
            counters["rotations"] += 1
            return self._rotate_right(node)
        if balance < -1:
            if self._balance_factor(node.right) > 0:
                counters["rotations"] += 1
                node.right = self._rotate_right(node.right)
            counters["rotations"] += 1
            return self._rotate_left(node)
        return node

    def _insert(self, node: _AVLNode | None, key: K, value: V, counters: dict) -> _AVLNode:
        if node is None:
            self._size += 1
            return _AVLNode(key, value)
        counters["comparisons"] += 1
        if key == node.key:
            node.value = value
            return node
        if key < node.key:
            node.left = self._insert(node.left, key, value, counters)
        else:
            node.right = self._insert(node.right, key, value, counters)
        return self._rebalance(node, counters)

    def _delete(self, node: _AVLNode | None, key: K, counters: dict) -> _AVLNode | None:
        if node is None:
            return None
        counters["comparisons"] += 1
        if key < node.key:
            node.left = self._delete(node.left, key, counters)
        elif key > node.key:
            node.right = self._delete(node.right, key, counters)
        else:
            counters["deleted"] = True
            if node.left is None:
                self._size -= 1
                return node.right
            if node.right is None:
                self._size -= 1
                return node.left
            successor = node.right
            while successor.left is not None:
                successor = successor.left
            node.key, node.value = successor.key, successor.value
            node.right = self._delete_min(node.right, counters)
        return self._rebalance(node, counters)

    def _delete_min(self, node: _AVLNode, counters: dict) -> _AVLNode | None:
        if node.left is None:
            self._size -= 1
            return node.right
        node.left = self._delete_min(node.left, counters)
        return self._rebalance(node, counters)

    def _in_order(self, node: _AVLNode | None, out: list) -> None:
        if node is None:
            return
        self._in_order(node.left, out)
        out.append((node.key, node.value))
        self._in_order(node.right, out)
