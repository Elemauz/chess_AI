"""AvlPositionIndex: indice ORDENADO (AVLTree) de las posiciones evaluadas durante la
busqueda en curso, clave = (valor_heuristico, node_id) para que el orden ascendente
del AVL sea el ranking de evaluaciones y `node_id` desempate valores repetidos sin
perder entradas (ver avl_tree.py para la justificacion de complejidad O(log n)).

Se llena con NodeEvaluated; NO participa en la decision del algoritmo (eso seria
mezclar estructuras de datos con IA), solo alimenta el panel de ranking de la
Analysis UI. Misma excepcion de dependencia que SearchTree/SearchGraph: se alimenta
exclusivamente via AnalysisEventDispatcher desde un unico hilo. Esto importa aun mas
aqui que en los otros dos: un AVL enlazado por punteros (`.left`/`.right`) mutado a
mitad de una rotacion por un hilo mientras otro lo recorre puede corromper la
estructura (ciclos, nodos perdidos), no solo lanzar una excepcion de iteracion.
"""

from chess_ai_lab.datastructures.avl_tree import AVLTree
from chess_ai_lab.instrumentation import events


class AvlPositionIndex:
    def __init__(self, on_operation=None) -> None:
        self._on_operation = on_operation
        self.tree: AVLTree = AVLTree(on_operation=on_operation)
        self._handlers = {
            events.SearchStarted: lambda e: self.clear(),
            events.NodeEvaluated: self._on_node_evaluated,
        }

    def clear(self) -> None:
        self.tree = AVLTree(on_operation=self._on_operation)

    def handle_event(self, event: events.SearchEvent) -> None:
        handler = self._handlers.get(type(event))
        if handler is not None:
            handler(event)

    def _on_node_evaluated(self, event: events.NodeEvaluated) -> None:
        self.tree.insert((event.value, event.node_id), event.node_id)

    def best_lines(self, k: int = 10) -> list[tuple[float, int]]:
        return [(value, node_id) for (value, node_id), _ in self.tree.best_k(k, reverse=True)]

    def worst_lines(self, k: int = 10) -> list[tuple[float, int]]:
        return [(value, node_id) for (value, node_id), _ in self.tree.best_k(k, reverse=False)]
