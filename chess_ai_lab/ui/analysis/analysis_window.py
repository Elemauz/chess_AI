"""AnalysisWindow: ventana INDEPENDIENTE dedicada solo a observar el algoritmo en
vivo -- nunca muestra controles de partida (eso es Game UI).

Modelo de concurrencia: la busqueda corre en el hilo worker de SearchOrchestrator (o,
en modo C++, en ese mismo hilo mientras el motor nativo llama de vuelta a Python por
cada evento). `EventBus.publish()` desde ese hilo solo encola -- nunca ejecuta
codigo de MetricsCollector/SearchTree/SearchGraph/AvlPositionIndex directamente.

Esta ventana posee un AnalysisEventDispatcher que, en cada tick del QTimer (hilo de
la UI), drena la cola y alimenta a los cuatro consumidores. Mutacion (drenado) y
lectura (refresh de los paneles) quedan siempre en el MISMO hilo y en el MISMO
metodo, uno detras del otro: no hay ninguna ventana de concurrencia que otro hilo
pueda explotar, y por lo tanto no hace falta ningun lock. Esto reemplaza un diseño
anterior donde esos cuatro objetos se suscribian directamente al EventBus y se
mutaban desde el hilo de busqueda mientras esta ventana los leia desde el suyo -- una
condicion de carrera real que el motor Python rara vez disparaba pero que el motor
C++ (mucho mas rapido) volvio casi segura ("RuntimeError: dictionary changed size
during iteration" en SearchGraph). Ver instrumentation/event_bus.py y
instrumentation/analysis_event_dispatcher.py para el analisis completo.
"""

from PyQt6.QtCore import QTimer
from PyQt6.QtWidgets import QMainWindow, QTabWidget

from chess_ai_lab.application.search_strategy_builder import SearchComponents
from chess_ai_lab.instrumentation.analysis_event_dispatcher import AnalysisEventDispatcher
from chess_ai_lab.ui.analysis.graph_view_panel import GraphViewPanel
from chess_ai_lab.ui.analysis.metrics_panel import MetricsPanel
from chess_ai_lab.ui.analysis.tree_view_panel import TreeViewPanel

_BASE_INTERVAL_MS = 200

# Acota cuantos eventos se procesan por tick. El hilo de busqueda nunca espera a esto
# (solo hace queue.put); si un motor rapido acumula un lote mayor entre ticks, el
# sobrante se reparte en los siguientes ticks en vez de congelar la UI en uno solo.
_MAX_EVENTS_PER_TICK = 20_000


class AnalysisWindow(QMainWindow):
    def __init__(self, search_components: SearchComponents, animation_speed: float = 1.0) -> None:
        super().__init__()
        self.setWindowTitle("Chess AI Lab — Analisis en vivo")
        self.components = search_components

        consumers = [self.components.metrics_collector]
        for consumer in (self.components.search_tree, self.components.search_graph, self.components.avl_index):
            if consumer is not None:
                consumers.append(consumer)
        self._dispatcher = AnalysisEventDispatcher(self.components.event_bus, consumers)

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
        self._dispatcher.drain_and_dispatch(max_events=_MAX_EVENTS_PER_TICK)
        self.metrics_panel.refresh(self.components.metrics_collector.snapshot())
        self.tree_panel.refresh(self.components.search_tree)
        self.graph_panel.refresh(self.components.search_graph)
