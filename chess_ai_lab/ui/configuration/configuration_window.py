"""ConfigurationWindow: panel PREVIO al inicio de la partida. Su unica salida es un
ExperimentConfig (via la senal `start_requested`); no conoce GameSession, EventBus ni
ningun algoritmo concreto -- de eso se encarga quien reciba la senal (bootstrap.py)."""

from PyQt6.QtCore import pyqtSignal
from PyQt6.QtWidgets import (
    QComboBox,
    QDoubleSpinBox,
    QFormLayout,
    QLineEdit,
    QMainWindow,
    QPushButton,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)

from chess_ai_lab.algorithms.evaluation.evaluator_registry import available_evaluators
from chess_ai_lab.application.difficulty_profile import available_difficulties, get_difficulty_profile
from chess_ai_lab.application.experiment_config import ExperimentConfig
from chess_ai_lab.domain.enums import Color
from chess_ai_lab.ui.configuration.algorithm_toggles_form import AlgorithmTogglesForm


class ConfigurationWindow(QMainWindow):
    start_requested = pyqtSignal(object)  # ExperimentConfig

    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("Chess AI Lab — Configuracion del experimento")

        central = QWidget()
        layout = QVBoxLayout(central)
        form_layout = QFormLayout()

        self.label_edit = QLineEdit("experimento")
        form_layout.addRow("Etiqueta del experimento:", self.label_edit)

        self.difficulty_combo = QComboBox()
        self.difficulty_combo.addItems(available_difficulties())
        self.difficulty_combo.setCurrentText("intermediate")
        form_layout.addRow("Dificultad:", self.difficulty_combo)

        self.depth_spin = QSpinBox()
        self.depth_spin.setRange(1, 6)
        self.depth_spin.setValue(get_difficulty_profile("intermediate").search_depth)
        form_layout.addRow("Profundidad de busqueda:", self.depth_spin)

        self.evaluation_combo = QComboBox()
        self.evaluation_combo.addItems(available_evaluators())
        self.evaluation_combo.setCurrentText("material_positional")
        form_layout.addRow("Funcion heuristica:", self.evaluation_combo)

        self.color_combo = QComboBox()
        self.color_combo.addItems(["Blancas", "Negras"])
        form_layout.addRow("Color del jugador:", self.color_combo)

        self.animation_speed_spin = QDoubleSpinBox()
        self.animation_speed_spin.setRange(0.0, 5.0)
        self.animation_speed_spin.setSingleStep(0.1)
        self.animation_speed_spin.setValue(1.0)
        form_layout.addRow("Velocidad de animacion:", self.animation_speed_spin)

        layout.addLayout(form_layout)

        self.toggles_form = AlgorithmTogglesForm()
        layout.addWidget(self.toggles_form)

        self.start_button = QPushButton("Iniciar partida")
        self.start_button.clicked.connect(self._emit_start_requested)
        layout.addWidget(self.start_button)

        self.setCentralWidget(central)

        self.difficulty_combo.currentTextChanged.connect(self._apply_difficulty_preset)

    def _apply_difficulty_preset(self, difficulty_name: str) -> None:
        profile = get_difficulty_profile(difficulty_name)
        self.depth_spin.setValue(profile.search_depth)

    def build_config(self) -> ExperimentConfig:
        toggles = self.toggles_form
        return ExperimentConfig(
            enable_alpha_beta_pruning=toggles.alpha_beta_checkbox.isChecked(),
            search_depth=self.depth_spin.value(),
            enable_transposition_table=toggles.tt_checkbox.isChecked(),
            enable_zobrist_hashing=toggles.zobrist_checkbox.isChecked(),
            enable_avl_index=toggles.avl_checkbox.isChecked(),
            enable_move_ordering=toggles.move_ordering_checkbox.isChecked(),
            enable_mvv_lva=toggles.mvv_lva_checkbox.isChecked(),
            enable_killer_moves=toggles.killer_moves_checkbox.isChecked(),
            enable_history_heuristic=toggles.history_heuristic_checkbox.isChecked(),
            show_search_tree=toggles.show_tree_checkbox.isChecked(),
            show_state_graph=toggles.show_graph_checkbox.isChecked(),
            evaluation_function_name=self.evaluation_combo.currentText(),
            player_color=Color.WHITE if self.color_combo.currentText() == "Blancas" else Color.BLACK,
            difficulty=self.difficulty_combo.currentText(),
            animation_speed=self.animation_speed_spin.value(),
            experiment_label=self.label_edit.text() or "experimento",
        )

    def _emit_start_requested(self) -> None:
        self.start_requested.emit(self.build_config())
