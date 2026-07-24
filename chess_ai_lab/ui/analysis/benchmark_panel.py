"""BenchmarkWindow: panel de comparacion Python vs Hibrido vs C++ sobre la misma
posicion/profundidad, pensado para la sustentacion. Se abre en vez de Game UI +
Analysis UI cuando la Configuration UI elige "Benchmark" como Motor de IA.

Corre BenchmarkService en un hilo de fondo (puede tardar varios segundos, sobre todo
por el motor Python sin poda) para no congelar la ventana, siguiendo el mismo patron
de senales Qt que SearchOrchestrator/GameController usan para Game UI.
"""

import threading

from PyQt6.QtCore import pyqtSignal
from PyQt6.QtWidgets import (
    QHeaderView,
    QLabel,
    QMainWindow,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from chess_ai_lab.application.benchmark_report import BenchmarkReport
from chess_ai_lab.application.benchmark_service import BenchmarkService
from chess_ai_lab.application.experiment_config import ExperimentConfig

_COLUMN_LABELS = ["Motor", "Jugada", "Valor", "Nodos visitados", "Nodos evaluados", "Nodos podados", "Tiempo (s)"]


class BenchmarkWindow(QMainWindow):
    benchmark_completed = pyqtSignal(object)  # BenchmarkReport
    benchmark_failed = pyqtSignal(str)

    def __init__(self, config: ExperimentConfig) -> None:
        super().__init__()
        self.setWindowTitle("Chess AI Lab — Benchmark de motores")
        self._config = config
        self._service = BenchmarkService()
        self._thread: threading.Thread | None = None

        central = QWidget()
        layout = QVBoxLayout(central)

        self.status_label = QLabel(
            f"Posicion inicial — profundidad {config.search_depth} — "
            f"compara Python / Híbrido / C++ con la misma configuracion de algoritmo."
        )
        self.run_button = QPushButton("Ejecutar Benchmark")
        self.run_button.clicked.connect(self._run_benchmark)

        self.table = QTableWidget(0, len(_COLUMN_LABELS))
        self.table.setHorizontalHeaderLabels(_COLUMN_LABELS)
        self.table.verticalHeader().setVisible(False)
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)

        self.agreement_label = QLabel("")

        layout.addWidget(self.status_label)
        layout.addWidget(self.run_button)
        layout.addWidget(self.table)
        layout.addWidget(self.agreement_label)
        self.setCentralWidget(central)

        self.benchmark_completed.connect(self._on_report_ready)
        self.benchmark_failed.connect(self._on_error)

    def _run_benchmark(self) -> None:
        if self._thread is not None and self._thread.is_alive():
            return
        self.run_button.setEnabled(False)
        self.status_label.setText("Ejecutando benchmark (Python puede tardar varios segundos sin poda)...")

        def _run() -> None:
            try:
                report = self._service.run(self._config)
            except Exception as exc:  # noqa: BLE001 - se reporta via senal, no se silencia
                self.benchmark_failed.emit(str(exc))
                return
            self.benchmark_completed.emit(report)

        self._thread = threading.Thread(target=_run, daemon=True, name="BenchmarkService")
        self._thread.start()

    def _on_report_ready(self, report: BenchmarkReport) -> None:
        self.run_button.setEnabled(True)
        self.status_label.setText(f"Profundidad {self._config.search_depth} — posicion inicial")

        speedups = report.speedup_vs_python()
        self.table.setRowCount(len(report.rows))
        for row_idx, row in enumerate(report.rows):
            values = [
                row.engine_backend.label_es,
                row.best_move_uci or "-",
                f"{row.value:.1f}",
                str(row.nodes_visited),
                str(row.nodes_evaluated),
                str(row.nodes_pruned),
                f"{row.elapsed_seconds:.4f}  (x{speedups[row.engine_backend]:.1f})",
            ]
            for col, text in enumerate(values):
                self.table.setItem(row_idx, col, QTableWidgetItem(text))

        if report.moves_agree:
            self.agreement_label.setText("Los tres motores coinciden en la jugada elegida.")
        else:
            self.agreement_label.setText(
                "Los motores NO coinciden en la jugada elegida "
                "(posible empate de valor con move ordering distinto)."
            )

    def _on_error(self, message: str) -> None:
        self.run_button.setEnabled(True)
        self.status_label.setText(f"Error ejecutando el benchmark: {message}")
