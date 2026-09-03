import pytest
import respx
from httpx import ASGITransport, AsyncClient

from app.core.rate_limit import analysis_rate_limiter
from app.main import app
from app.services import pokeapi as pokeapi_service

# Respuesta real de PokeAPI (recortada a los campos que nos importan), capturada
# a mano en la Fase 1 contra https://pokeapi.co/api/v2/pokemon/pikachu.
RAW_PIKACHU = {
    "id": 25,
    "name": "pikachu",
    "sprites": {
        "front_default": "https://raw.githubusercontent.com/PokeAPI/sprites/master/sprites/pokemon/25.png"
    },
    "types": [{"type": {"name": "electric"}}],
    "abilities": [{"ability": {"name": "static"}}, {"ability": {"name": "lightning-rod"}}],
    "stats": [
        {"stat": {"name": "hp"}, "base_stat": 35},
        {"stat": {"name": "attack"}, "base_stat": 55},
        {"stat": {"name": "defense"}, "base_stat": 40},
        {"stat": {"name": "special-attack"}, "base_stat": 50},
        {"stat": {"name": "special-defense"}, "base_stat": 50},
        {"stat": {"name": "speed"}, "base_stat": 90},
    ],
}


@pytest.fixture
async def client():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac


@pytest.fixture
def mocked_pokeapi():
    with respx.mock(base_url="https://pokeapi.co/api/v2") as mock:
        yield mock


@pytest.fixture(autouse=True)
def _reset_pokeapi_cache():
    # El cache TTL de app/services/pokeapi.py vive a nivel módulo (singleton).
    # Sin este reset, un test que popula "pikachu" en el cache haría que un
    # test posterior que espera un 502 (mockeando un fallo de red) reciba en
    # cambio el valor cacheado del test anterior — un false negative silencioso.
    pokeapi_service._cache.clear()
    yield


@pytest.fixture(autouse=True)
def _reset_rate_limiter():
    # Mismo motivo que el fixture de arriba: el ASGI test client no manda una
    # IP real (request.client es None → cae en la key "unknown"), así que SIN
    # este reset, los ~7 tests que pegan a /analysis o /analysis/stream en
    # toda la suite comparten el mismo cupo y el test 6 en adelante fallaría
    # con un 429 que no tiene nada que ver con lo que ese test intenta probar.
    analysis_rate_limiter.clear()
    yield
