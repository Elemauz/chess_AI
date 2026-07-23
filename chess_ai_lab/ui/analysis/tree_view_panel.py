"""TreeViewPanel: dibuja el ARBOL de recursion (SearchTree) en vivo con un
QTreeWidget. Se acota a `max_nodes` para que la UI siga respondiendo cuando el
arbol tiene miles de nodos (profundidades 4+); el recorte se declara explicitamente
en pantalla en vez de ocultarse."""

from PyQt6.QtWidgets import QLabel, QTreeWidget, QTreeWidgetItem, QVBoxLayout, QWidget

from chess_ai_lab.datastructures.search_tree import SearchTree
from chess_ai_lab.datastructures.search_tree_node import SearchTreeNode


class TreeViewPanel(QWidget):
    def __init__(self, max_nodes: int = 400, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._max_nodes = max_nodes
        layout = QVBoxLayout(self)
        self.info_label = QLabel("Arbol de busqueda")
        self.tree_widget = QTreeWidget()
        self.tree_widget.setHeaderLabels(["Nodo", "Jugada", "Profundidad", "Alpha", "Beta", "Valor", "Podas"])
        layout.addWidget(self.info_label)
        layout.addWidget(self.tree_widget)

    def refresh(self, search_tree: SearchTree | None) -> None:
        self.tree_widget.clear()
        if search_tree is None or search_tree.root_id is None:
            self.info_label.setText("Arbol de busqueda (desactivado)")
            return

        total = len(search_tree.nodes)
        shown = min(total, self._max_nodes)
        self.info_label.setText(f"Arbol de busqueda — mostrando {shown} de {total} nodos")

        root = search_tree.nodes[search_tree.root_id]
        remaining = [shown]
        root_item = self._make_item(root)
        self.tree_widget.addTopLevelItem(root_item)
        self._add_children(root, search_tree, root_item, remaining)
        self.tree_widget.expandToDepth(2)

    def _add_children(self, node: SearchTreeNode, tree: SearchTree, parent_item: QTreeWidgetItem, remaining: list[int]) -> None:
        for child_id in node.children:
            if remaining[0] <= 0:
                return
            child = tree.nodes.get(child_id)
            if child is None:
                continue
            remaining[0] -= 1
            child_item = self._make_item(child)
            parent_item.addChild(child_item)
            self._add_children(child, tree, child_item, remaining)

    @staticmethod
    def _fmt_bound(value: float) -> str:
        if value == float("-inf"):
            return "-inf"
        if value == float("inf"):
            return "+inf"
        return f"{value:.1f}"

    @classmethod
    def _make_item(cls, node: SearchTreeNode) -> QTreeWidgetItem:
        move_text = str(node.move) if node.move is not None else "(raiz)"
        value_text = f"{node.value:.1f}" if node.value is not None else ""
        return QTreeWidgetItem([
            str(node.node_id), move_text, str(node.depth),
            cls._fmt_bound(node.alpha), cls._fmt_bound(node.beta),
            value_text, str(node.pruned_siblings) if node.pruned_siblings else "",
        ])
