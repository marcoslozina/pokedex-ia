from unittest.mock import AsyncMock, MagicMock

import httpx

from app.core.config import settings
from app.core.rate_limit import analysis_rate_limiter
from tests.conftest import RAW_PIKACHU


def _fake_openai_client(content: str = "análisis"):
    message = MagicMock(content=content)
    completion = MagicMock(choices=[MagicMock(message=message)])
    client = MagicMock()
    client.chat.completions.create = AsyncMock(return_value=completion)
    return client


async def test_analysis_endpoint_allows_requests_under_the_limit(
    client, mocked_pokeapi, monkeypatch
):
    mocked_pokeapi.get("/pokemon/pikachu").mock(return_value=httpx.Response(200, json=RAW_PIKACHU))
    fake_openai = _fake_openai_client()
    monkeypatch.setattr("app.services.llm.AsyncOpenAI", lambda **kwargs: fake_openai)

    for _ in range(settings.analysis_rate_limit_max):
        response = await client.post("/pokemon/pikachu/analysis")
        assert response.status_code == 200


async def test_analysis_endpoint_blocks_after_the_limit_with_429(
    client, mocked_pokeapi, monkeypatch
):
    mocked_pokeapi.get("/pokemon/pikachu").mock(return_value=httpx.Response(200, json=RAW_PIKACHU))
    fake_openai = _fake_openai_client()
    monkeypatch.setattr("app.services.llm.AsyncOpenAI", lambda **kwargs: fake_openai)

    for _ in range(settings.analysis_rate_limit_max):
        await client.post("/pokemon/pikachu/analysis")

    response = await client.post("/pokemon/pikachu/analysis")

    assert response.status_code == 429
    detail = response.json()["detail"].lower()
    assert "límite" in detail or "análisis" in detail


async def test_rate_limit_is_shared_across_different_pokemon_names(
    client, mocked_pokeapi, monkeypatch
):
    # El límite es por IP, no por Pokémon: pedir 5 análisis de nombres
    # distintos gasta el mismo cupo que pedir 5 veces el mismo — el costo
    # real (llamadas al LLM) es idéntico.
    names = ["pikachu", "bulbasaur", "charmander", "squirtle", "eevee"]
    assert len(names) == settings.analysis_rate_limit_max

    for name in names:
        raw = {**RAW_PIKACHU, "name": name}
        mocked_pokeapi.get(f"/pokemon/{name}").mock(return_value=httpx.Response(200, json=raw))

    fake_openai = _fake_openai_client()
    monkeypatch.setattr("app.services.llm.AsyncOpenAI", lambda **kwargs: fake_openai)

    for name in names:
        response = await client.post(f"/pokemon/{name}/analysis")
        assert response.status_code == 200

    response = await client.post("/pokemon/pikachu/analysis")
    assert response.status_code == 429


async def test_rate_limit_resets_after_the_window(client, mocked_pokeapi, monkeypatch):
    mocked_pokeapi.get("/pokemon/pikachu").mock(return_value=httpx.Response(200, json=RAW_PIKACHU))
    fake_openai = _fake_openai_client()
    monkeypatch.setattr("app.services.llm.AsyncOpenAI", lambda **kwargs: fake_openai)

    fake_now = [0.0]
    monkeypatch.setattr(analysis_rate_limiter, "_clock", lambda: fake_now[0])

    for _ in range(settings.analysis_rate_limit_max):
        response = await client.post("/pokemon/pikachu/analysis")
        assert response.status_code == 200

    blocked = await client.post("/pokemon/pikachu/analysis")
    assert blocked.status_code == 429

    # Sin dormir de verdad: adelantamos el clock inyectado más allá de la ventana.
    fake_now[0] += settings.analysis_rate_limit_window_seconds + 1

    allowed_again = await client.post("/pokemon/pikachu/analysis")
    assert allowed_again.status_code == 200
