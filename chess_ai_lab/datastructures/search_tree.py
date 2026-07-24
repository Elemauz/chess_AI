"""SearchTree: reconstruye el arbol de recursion (padre -> hijos, profundidad, orden
de visita) a partir de eventos. Es la contraparte "arbol puro" de SearchGraph (que en
cambio identifica nodos por estado y colapsa transposiciones).

No se suscribe directamente al EventBus: expone `handle_event`, pensado para ser
llamado por AnalysisEventDispatcher SIEMPRE desde el mismo hilo (el de la UI). Esto
es deliberado -no un descuido-: mutar `self.nodes` desde el hilo de busqueda mientras
la UI lo recorre en el suyo es exactamente la condicion de carrera que un motor de
busqueda rapido (C++) expone con alta probabilidad (ver instrumentation/event_bus.py).
Unica excepcion documentada a la regla "datastructures no depende de instrumentation":
esta clase es, por naturaleza, un traductor de eventos a estructura. La dependencia es
de un solo sentido (datastructures -> instrumentation.events) y nunca al reves.
"""

from chess_ai_lab.datastructures.search_tree_node import SearchTreeNode
from chess_ai_lab.instrumentation import events


class SearchTree:
    def __init__(self) -> None:
        self.nodes: dict[int, SearchTreeNode] = {}
        self.root_id: int | None = None
        self._handlers = {
            events.SearchStarted: lambda e: self.clear(),
            events.NodeVisited: self._on_node_visited,
            events.AlphaBetaUpdated: self._on_alpha_beta_updated,
            events.NodeEvaluated: self._on_node_evaluated,
            events.PruneEvent: self._on_prune,
        }

    def clear(self) -> None:
        self.nodes.clear()
        self.root_id = None

    def handle_event(self, event: events.SearchEvent) -> None:
        handler = self._handlers.get(type(event))
        if handler is not None:
            handler(event)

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
