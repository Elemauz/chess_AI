"""MetricsPanel: tabla con TODAS las metricas de MetricsSnapshot. Al generarse desde
`dataclasses.fields`, una metrica nueva agregada a MetricsSnapshot aparece aqui sola,
sin tocar este archivo (facil incorporacion de nuevas metricas, como pide el enunciado).
"""

from dataclasses import fields

from PyQt6.QtWidgets import QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget

from chess_ai_lab.instrumentation.metrics_snapshot import MetricsSnapshot

_LABELS = {
    "current_node_id": "Nodo actual",
    "current_depth": "Profundidad actual",
    "current_alpha": "Alpha",
    "current_beta": "Beta",
    "last_move_considered": "Movimiento evaluado",
    "last_evaluated_value": "Ultimo valor heuristico",
    "best_move_so_far": "Movimiento seleccionado",
    "best_value_so_far": "Valor de la mejor jugada",
    "nodes_visited": "Nodos explorados",
    "nodes_evaluated": "Nodos evaluados",
    "nodes_pruned": "Nodos podados",
    "backtracks": "Retrocesos (backtracking)",
    "leaves": "Hojas",
    "recursive_calls": "Llamadas recursivas",
    "prune_events": "Podas realizadas (eventos)",
    "branching_factor": "Factor de ramificacion",
    "tt_hits": "TT hits",
    "tt_misses": "TT misses",
    "tt_stores": "TT stores",
    "avl_insertions": "AVL inserciones",
    "avl_searches": "AVL busquedas",
    "avl_deletions": "AVL eliminaciones",
    "avl_rotations": "AVL rotaciones",
    "avl_comparisons": "AVL comparaciones",
    "elapsed_current_move": "Tiempo de esta jugada (s)",
    "elapsed_cumulative": "Tiempo acumulado (s)",
    "cpu_percent": "CPU (%)",
    "memory_mb": "Memoria (MB)",
    "cumulative_nodes_visited": "Nodos explorados (acumulado)",
    "cumulative_nodes_pruned": "Nodos podados (acumulado)",
    "cumulative_backtracks": "Retrocesos (acumulado)",
}
_FIELD_ORDER = [f.name for f in fields(MetricsSnapshot)]


class MetricsPanel(QWidget):
    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        layout = QVBoxLayout(self)
        self.table = QTableWidget(len(_FIELD_ORDER), 2)
        self.table.setHorizontalHeaderLabels(["Metrica", "Valor"])
        self.table.verticalHeader().setVisible(False)
        for row, field_name in enumerate(_FIELD_ORDER):
            self.table.setItem(row, 0, QTableWidgetItem(_LABELS.get(field_name, field_name)))
            self.table.setItem(row, 1, QTableWidgetItem(""))
        self.table.resizeColumnsToContents()
        layout.addWidget(self.table)

    def refresh(self, snapshot: MetricsSnapshot) -> None:
        for row, field_name in enumerate(_FIELD_ORDER):
            value = getattr(snapshot, field_name)
            self.table.item(row, 1).setText(self._format(value))

    @staticmethod
    def _format(value) -> str:
        if isinstance(value, float):
            return f"{value:.3f}"
        if value is None:
            return "-"
        return str(value)
