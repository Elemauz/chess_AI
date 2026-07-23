"""SearchGraph: grafo DIRIGIDO del espacio de estados (networkx.DiGraph), identificado
por hash de Zobrist en vez de por nodo de recursion. A diferencia de SearchTree, aqui
dos caminos distintos que llegan a la MISMA posicion comparten un unico nodo: el grafo
deja de ser un arbol y pasa a ser un DAG, exponiendo visualmente las transposiciones
que la Tabla de Transposicion esta explotando.

Misma excepcion documentada que SearchTree: observador del EventBus, dependencia de
un solo sentido hacia `instrumentation`.
"""

import networkx as nx

from chess_ai_lab.instrumentation import events
from chess_ai_lab.instrumentation.event_bus import EventBus


class SearchGraph:
    def __init__(self) -> None:
        self.graph: nx.DiGraph = nx.DiGraph()
        self._node_id_to_hash: dict[int, int] = {}

    def clear(self) -> None:
        self.graph.clear()
        self._node_id_to_hash.clear()

    def subscribe_to(self, event_bus: EventBus) -> None:
        event_bus.subscribe(events.SearchStarted, lambda e: self.clear())
        event_bus.subscribe(events.NodeVisited, self._on_node_visited)
        event_bus.subscribe(events.NodeEvaluated, self._on_node_evaluated)
        event_bus.subscribe(events.TranspositionTableProbed, self._on_tt_probed)

    def _on_node_visited(self, event: events.NodeVisited) -> None:
        state_hash = event.state_hash
        self._node_id_to_hash[event.node_id] = state_hash
        is_new = state_hash not in self.graph
        self.graph.add_node(state_hash, depth=event.depth, visit_count=(0 if is_new else self.graph.nodes[state_hash].get("visit_count", 0)) + 1)

        parent_hash = self._node_id_to_hash.get(event.parent_id) if event.parent_id is not None else None
        if parent_hash is not None:
            self.graph.add_edge(parent_hash, state_hash, move=event.move)

    def _on_node_evaluated(self, event: events.NodeEvaluated) -> None:
        state_hash = self._node_id_to_hash.get(event.node_id)
        if state_hash is not None and state_hash in self.graph:
            self.graph.nodes[state_hash]["value"] = event.value
            self.graph.nodes[state_hash]["is_leaf"] = event.is_leaf

    def _on_tt_probed(self, event: events.TranspositionTableProbed) -> None:
        if event.hit and event.key in self.graph:
            self.graph.nodes[event.key]["transposition_hit"] = (
                self.graph.nodes[event.key].get("transposition_hit", 0) + 1
            )

    def transposition_nodes(self) -> list[int]:
        """Nodos alcanzados mas de una vez: evidencia visual de transposiciones."""
        return [n for n, data in self.graph.nodes(data=True) if data.get("visit_count", 1) > 1]
