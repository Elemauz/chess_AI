"""AlgorithmTogglesForm: componente reutilizable con los checkboxes de algoritmo,
estructuras de optimizacion y move ordering. Solo lee/escribe sobre si mismo; no
conoce ExperimentConfig ni construye nada -- eso lo hace ConfigurationWindow."""

from PyQt6.QtWidgets import QCheckBox, QGroupBox, QVBoxLayout, QWidget


class AlgorithmTogglesForm(QWidget):
    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        layout = QVBoxLayout(self)

        self.alpha_beta_checkbox = QCheckBox("Poda Alpha-Beta (desactivar = Minimax puro)")
        self.alpha_beta_checkbox.setChecked(True)
        layout.addWidget(self.alpha_beta_checkbox)

        structures_box = QGroupBox("Estructuras de optimizacion")
        structures_layout = QVBoxLayout(structures_box)
        self.tt_checkbox = QCheckBox("Tabla de Transposicion")
        self.tt_checkbox.setChecked(True)
        self.zobrist_checkbox = QCheckBox("Hash de Zobrist")
        self.zobrist_checkbox.setChecked(True)
        self.avl_checkbox = QCheckBox("Indice AVL de posiciones evaluadas")
        self.avl_checkbox.setChecked(True)
        for cb in (self.tt_checkbox, self.zobrist_checkbox, self.avl_checkbox):
            structures_layout.addWidget(cb)
        layout.addWidget(structures_box)

        ordering_box = QGroupBox("Move Ordering")
        ordering_layout = QVBoxLayout(ordering_box)
        self.move_ordering_checkbox = QCheckBox("Habilitar Move Ordering")
        self.move_ordering_checkbox.setChecked(True)
        self.mvv_lva_checkbox = QCheckBox("MVV-LVA")
        self.mvv_lva_checkbox.setChecked(True)
        self.killer_moves_checkbox = QCheckBox("Killer Moves")
        self.killer_moves_checkbox.setChecked(True)
        self.history_heuristic_checkbox = QCheckBox("History Heuristic")
        self.history_heuristic_checkbox.setChecked(True)
        for cb in (
            self.move_ordering_checkbox, self.mvv_lva_checkbox,
            self.killer_moves_checkbox, self.history_heuristic_checkbox,
        ):
            ordering_layout.addWidget(cb)
        layout.addWidget(ordering_box)

        visualization_box = QGroupBox("Visualizacion (Analysis UI)")
        visualization_layout = QVBoxLayout(visualization_box)
        self.show_tree_checkbox = QCheckBox("Arbol de busqueda")
        self.show_tree_checkbox.setChecked(True)
        self.show_graph_checkbox = QCheckBox("Grafo de estados")
        self.show_graph_checkbox.setChecked(True)
        visualization_layout.addWidget(self.show_tree_checkbox)
        visualization_layout.addWidget(self.show_graph_checkbox)
        layout.addWidget(visualization_box)

        self.move_ordering_checkbox.toggled.connect(self._sync_move_ordering_children)

    def _sync_move_ordering_children(self, enabled: bool) -> None:
        for cb in (self.mvv_lva_checkbox, self.killer_moves_checkbox, self.history_heuristic_checkbox):
            cb.setEnabled(enabled)
