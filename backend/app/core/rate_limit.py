import time
from collections.abc import Callable

from fastapi import HTTPException, Request

from app.core.config import settings


class RateLimiter:
    """Ventana fija por key: máximo `max_requests` pedidos cada `window_seconds`.

    Fixed window a propósito, no sliding window: es más simple de razonar y de
    testear con un clock inyectable. El trade-off consciente es el clásico
    "burst en el borde de la ventana" (2x el límite si el cliente pega justo
    antes y justo después de que la ventana rote) — para este volumen no vale
    la complejidad extra de un sliding window o un token bucket.
    """

    def __init__(
        self, max_requests: int, window_seconds: float, clock: Callable[[], float] = time.monotonic
    ):
        self._max_requests = max_requests
        self._window_seconds = window_seconds
        self._clock = clock
        self._buckets: dict[str, tuple[float, int]] = {}

    def is_allowed(self, key: str) -> bool:
        now = self._clock()
        window_start, count = self._buckets.get(key, (now, 0))

        if now - window_start >= self._window_seconds:
            window_start, count = now, 0

        if count >= self._max_requests:
            self._buckets[key] = (window_start, count)
            return False

        self._buckets[key] = (window_start, count + 1)
        return True

    def clear(self) -> None:
        self._buckets.clear()


# Singleton a nivel módulo, igual que el TTLCache de pokeapi.py — mismo
# gotcha de tests: hay que resetearlo entre corridas (ver conftest.py).
analysis_rate_limiter = RateLimiter(
    max_requests=settings.analysis_rate_limit_max,
    window_seconds=settings.analysis_rate_limit_window_seconds,
)


def enforce_analysis_rate_limit(request: Request) -> None:
    """Dependency de FastAPI: 429 si esta IP ya gastó su cupo de análisis.

    Rate limit por IP, no por Pokémon — pedir el análisis de 5 Pokémon
    distintos cuenta igual que pedir el mismo 5 veces. El costo es el mismo
    para nosotros (5 llamadas al LLM) sea cual sea el nombre.
    """
    client_ip = request.client.host if request.client else "unknown"
    if not analysis_rate_limiter.is_allowed(client_ip):
        raise HTTPException(
            status_code=429,
            detail=(
                f"Demasiados pedidos de análisis. Límite: "
                f"{settings.analysis_rate_limit_max} cada "
                f"{int(settings.analysis_rate_limit_window_seconds)}s."
            ),
        )
