from chess_ai_lab.instrumentation.analysis_event_dispatcher import AnalysisEventDispatcher
from chess_ai_lab.instrumentation.event_bus import EventBus
from chess_ai_lab.instrumentation.events import NodeVisited, SearchStarted


class _RecordingConsumer:
    def __init__(self):
        self.received = []

    def handle_event(self, event):
        self.received.append(event)


def test_dispatcher_delivers_events_in_order_to_every_consumer():
    bus = EventBus()
    a, b = _RecordingConsumer(), _RecordingConsumer()
    dispatcher = AnalysisEventDispatcher(bus, [a, b])

    bus.publish(SearchStarted(depth=3))
    bus.publish(NodeVisited(node_id=0, parent_id=None, depth=3))
    bus.publish(NodeVisited(node_id=1, parent_id=0, depth=2))

    count = dispatcher.drain_and_dispatch()

    assert count == 3
    assert [type(e) for e in a.received] == [SearchStarted, NodeVisited, NodeVisited]
    assert [type(e) for e in b.received] == [SearchStarted, NodeVisited, NodeVisited]
    assert a.received[1].node_id == 0 and a.received[2].node_id == 1


def test_dispatcher_respects_max_events_and_carries_over_remainder():
    bus = EventBus()
    consumer = _RecordingConsumer()
    dispatcher = AnalysisEventDispatcher(bus, [consumer])

    for i in range(10):
        bus.publish(NodeVisited(node_id=i, parent_id=None, depth=0))

    first_batch = dispatcher.drain_and_dispatch(max_events=4)
    second_batch = dispatcher.drain_and_dispatch(max_events=4)
    third_batch = dispatcher.drain_and_dispatch(max_events=4)

    assert (first_batch, second_batch, third_batch) == (4, 4, 2)
    assert [e.node_id for e in consumer.received] == list(range(10))


def test_dispatcher_with_no_pending_events_is_a_noop():
    bus = EventBus()
    consumer = _RecordingConsumer()
    dispatcher = AnalysisEventDispatcher(bus, [consumer])
    assert dispatcher.drain_and_dispatch() == 0
    assert consumer.received == []
