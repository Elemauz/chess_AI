"""SearchOrchestrator: ejecuta la busqueda de la IA en un hilo worker para no bloquear
Game UI ni Analysis UI. La comunicacion de progreso NO pasa por aqui: va por el
EventBus de `session.search.event_bus`, que las UIs consumen via `drain()` en su propio
hilo (ver instrumentation/event_bus.py). Este orquestador solo entrega el resultado
FINAL via callback, y quien lo reciba es responsable de no tocar widgets Qt desde el
hilo worker (marshaling con signals, como hace ui/game/game_controller.py).
"""

import threading
from collections.abc import Callable

from chess_ai_lab.algorithms.search_result import SearchResult
from chess_ai_lab.application.game_session import GameSession


class SearchOrchestrator:
    def __init__(self, session: GameSession) -> None:
        self._session = session
        self._thread: threading.Thread | None = None
        self._lock = threading.Lock()

    @property
    def is_running(self) -> bool:
        with self._lock:
            return self._is_running_unlocked()

    def _is_running_unlocked(self) -> bool:
        return self._thread is not None and self._thread.is_alive()

    def request_ai_move_async(
        self,
        on_complete: Callable[[SearchResult], None],
        on_error: Callable[[Exception], None] | None = None,
    ) -> None:
        with self._lock:
            if self._is_running_unlocked():
                raise RuntimeError("Ya hay una busqueda en curso")

            def _run() -> None:
                try:
                    result = self._session.play_ai_move()
                except Exception as exc:  # noqa: BLE001 - se reporta via callback, no se silencia
                    if on_error is not None:
                        on_error(exc)
                    return
                on_complete(result)

            self._thread = threading.Thread(target=_run, daemon=True, name="SearchOrchestrator")
            self._thread.start()

    def wait_until_done(self, timeout: float | None = None) -> None:
        thread = self._thread
        if thread is not None:
            thread.join(timeout=timeout)
