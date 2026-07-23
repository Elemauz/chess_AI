"""SearchTree: reconstruye el arbol de recursion (padre -> hijos, profundidad, orden
de visita) escuchando el EventBus. Es la contraparte "arbol puro" de SearchGraph
(que en cambio identifica nodos por estado y colapsa transposiciones).

Unica excepcion documentada a la regla "datastructures no depende de instrumentation":
esta clase es, por naturaleza, un observador del stream de eventos -- su unico trabajo
es traducir eventos en una estructura. La dependencia es de un solo sentido
(datastructures -> instrumentation.events/event_bus) y nunca al reves.
"""

from chess_ai_lab.datastructures.search_tree_node import SearchTreeNode
from chess_ai_lab.instrumentation import events
from chess_ai_lab.instrumentation.event_bus import EventBus


class SearchTree:
    def __init__(self) -> None:
        self.nodes: dict[int, SearchTreeNode] = {}
        self.root_id: int | None = None

    def clear(self) -> None:
        self.nodes.clear()
        self.root_id = None

    def subscribe_to(self, event_bus: EventBus) -> None:
        event_bus.subscribe(events.SearchStarted, lambda e: self.clear())
        event_bus.subscribe(events.NodeVisited, self._on_node_visited)
        event_bus.subscribe(events.AlphaBetaUpdated, self._on_alpha_beta_updated)
        event_bus.subscribe(events.NodeEvaluated, self._on_node_evaluated)
        event_bus.subscribe(events.PruneEvent, self._on_prune)

    def _on_node_visited(self, event: events.NodeVisited) -> None:
        node = SearchTreeNode(
            node_id=event.node_id, parent_id=event.parent_id, depth=event.depth, move=event.move
        )
        self.nodes[event.node_id] = node
        if event.parent_id is None:
            self.root_id = event.node_id
        else:
            parent = self.nodes.get(event.parent_id)
            if parent is not None:
                parent.children.append(event.node_id)

    def _on_alpha_beta_updated(self, event: events.AlphaBetaUpdated) -> None:
        node = self.nodes.get(event.node_id)
        if node is not None:
            node.alpha, node.beta = event.alpha, event.beta

    def _on_node_evaluated(self, event: events.NodeEvaluated) -> None:
        node = self.nodes.get(event.node_id)
        if node is not None:
            node.value = event.value
            node.is_leaf = event.is_leaf

    def _on_prune(self, event: events.PruneEvent) -> None:
        node = self.nodes.get(event.node_id)
        if node is not None:
            node.pruned_siblings += event.moves_skipped
