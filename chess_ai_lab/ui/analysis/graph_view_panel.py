"""GraphViewPanel: dibuja el GRAFO dirigido de estados (SearchGraph) en vivo con
matplotlib embebido. A diferencia de TreeViewPanel, aqui los nodos son posiciones
(hash de Zobrist): cuando dos caminos distintos llegan a la misma posicion, se ve
literalmente como dos aristas entrando al mismo nodo (transposicion), en vez de
duplicarse como en el arbol de recursion puro.

Igual que el arbol, se acota a `max_nodes` para no congelar la UI con grafos grandes.
"""

import networkx as nx
from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg
from matplotlib.figure import Figure
from PyQt6.QtWidgets import QLabel, QVBoxLayout, QWidget

from chess_ai_lab.datastructures.search_graph import SearchGraph


class GraphViewPanel(QWidget):
    def __init__(self, max_nodes: int = 150, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._max_nodes = max_nodes
        layout = QVBoxLayout(self)
        self.info_label = QLabel("Grafo de estados")
        self.figure = Figure(figsize=(5, 4))
        self.canvas = FigureCanvasQTAgg(self.figure)
        self.ax = self.figure.add_subplot(111)
        layout.addWidget(self.info_label)
        layout.addWidget(self.canvas)

    def refresh(self, search_graph: SearchGraph | None) -> None:
        self.ax.clear()
        if search_graph is None or search_graph.graph.number_of_nodes() == 0:
            self.info_label.setText("Grafo de estados (desactivado)")
            self.canvas.draw_idle()
            return

        total_nodes = search_graph.graph.number_of_nodes()
        transpositions = len(search_graph.transposition_nodes())
        nodes_to_draw = list(search_graph.graph.nodes)[: self._max_nodes]
        subgraph = search_graph.graph.subgraph(nodes_to_draw)
        shown = subgraph.number_of_nodes()
        self.info_label.setText(
            f"Grafo de estados — mostrando {shown} de {total_nodes} nodos "
            f"| transposiciones detectadas: {transpositions}"
        )

        colors = [
            "#e74c3c" if subgraph.nodes[n].get("visit_count", 1) > 1 else "#3498db"
            for n in subgraph.nodes
        ]
        layout_positions = nx.spring_layout(subgraph, seed=1)
        nx.draw(
            subgraph, pos=layout_positions, ax=self.ax, node_color=colors,
            node_size=120, with_labels=False, arrows=True, arrowsize=6, width=0.5,
        )
        self.canvas.draw_idle()
