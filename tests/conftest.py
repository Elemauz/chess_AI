"""Utilidades compartidas de test.

`SearchComponents` ya no se auto-suscribe al EventBus (ver
application/search_strategy_builder.py): MetricsCollector/SearchTree/SearchGraph/
AvlPositionIndex solo se alimentan cuando algo los conecta a un
AnalysisEventDispatcher y lo drena. En la app real eso lo hace AnalysisWindow desde
el hilo de la UI; en un test de un solo hilo, drenar sincronicamente justo despues de
buscar es igual de seguro (nada mas corre concurrentemente en ese punto).
"""

from chess_ai_lab.application.search_strategy_builder import SearchComponents
from chess_ai_lab.instrumentation.analysis_event_dispatcher import AnalysisEventDispatcher


def drain_components(components: SearchComponents) -> int:
    consumers = [components.metrics_collector]
    consumers.extend(
        c for c in (components.search_tree, components.search_graph, components.avl_index) if c is not None
    )
    return AnalysisEventDispatcher(components.event_bus, consumers).drain_and_dispatch()
