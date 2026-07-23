"""AnalysisWindow: ventana INDEPENDIENTE dedicada solo a observar el algoritmo en
vivo -- nunca muestra controles de partida (eso es Game UI).

Modelo de concurrencia: la busqueda corre en el hilo worker de SearchOrchestrator.
MetricsCollector/SearchTree/SearchGraph/AvlPositionIndex se suscriben de forma
SINCRONA al EventBus (ver instrumentation/event_bus.py) y por lo tanto mutan su
estado interno desde ese mismo hilo worker. Esta ventana NUNCA toca esos objetos
desde un callback de evento: solo los LEE periodicamente desde un QTimer que corre
en el hilo de la UI, y solo entonces actualiza widgets. Es una simplificacion
deliberada (sin locks en las estructuras de visualizacion) razonable para una
herramienta didactica de un solo usuario; MetricsCollector si usa lock porque su
snapshot ademas se usa para exportar/comparar resultados.
"""

from PyQt6.QtCore import QTimer
from PyQt6.QtWidgets import QMainWindow, QTabWidget

from chess_ai_lab.application.search_strategy_builder import SearchComponents
from chess_ai_lab.ui.analysis.graph_view_panel import GraphViewPanel
from chess_ai_lab.ui.analysis.metrics_panel import MetricsPanel
from chess_ai_lab.ui.analysis.tree_view_panel import TreeViewPanel

_BASE_INTERVAL_MS = 200


class AnalysisWindow(QMainWindow):
    def __init__(self, search_components: SearchComponents, animation_speed: float = 1.0) -> None:
        super().__init__()
        self.setWindowTitle("Chess AI Lab — Analisis en vivo")
        self.components = search_components

        tabs = QTabWidget()
        self.metrics_panel = MetricsPanel()
        self.tree_panel = TreeViewPanel()
        self.graph_panel = GraphViewPanel()
        tabs.addTab(self.metrics_panel, "Metricas")
        tabs.addTab(self.tree_panel, "Arbol de busqueda")
        tabs.addTab(self.graph_panel, "Grafo de estados")
        self.setCentralWidget(tabs)

        interval_ms = max(50, int(_BASE_INTERVAL_MS * max(animation_speed, 0.1)))
        self.timer = QTimer(self)
        self.timer.timeout.connect(self._refresh_all)
        self.timer.start(interval_ms)

    def _refresh_all(self) -> None:
        self.metrics_panel.refresh(self.components.metrics_collector.snapshot())
        self.tree_panel.refresh(self.components.search_tree)
        self.graph_panel.refresh(self.components.search_graph)
