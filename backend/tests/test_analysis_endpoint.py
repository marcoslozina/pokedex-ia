from unittest.mock import AsyncMock, MagicMock

import httpx
from openai import APITimeoutError

from tests.conftest import RAW_PIKACHU


def _fake_openai_client(content: str | None = None, side_effect=None):
    """AsyncOpenAI mockeado: responde `content` en el chat completion, o tira `side_effect`."""
    client = MagicMock()
    if side_effect is not None:
        client.chat.completions.create = AsyncMock(side_effect=side_effect)
    else:
        message = MagicMock(content=content)
        choice = MagicMock(message=message)
        completion = MagicMock(choices=[choice])
        client.chat.completions.create = AsyncMock(return_value=completion)
    return client


async def test_post_analysis_success(client, mocked_pokeapi, monkeypatch):
    mocked_pokeapi.get("/pokemon/pikachu").mock(
        return_value=httpx.Response(200, json=RAW_PIKACHU)
    )
    fake_openai = _fake_openai_client(content="Pikachu es rápido pero frágil...")
    monkeypatch.setattr("app.services.llm.AsyncOpenAI", lambda **kwargs: fake_openai)

    response = await client.post("/pokemon/pikachu/analysis")

    assert response.status_code == 200
    body = response.json()
    assert body["name"] == "pikachu"
    assert body["analysis"] == "Pikachu es rápido pero frágil..."
    fake_openai.chat.completions.create.assert_awaited_once()


async def test_post_analysis_pokemon_not_found_never_calls_llm(client, mocked_pokeapi, monkeypatch):
    mocked_pokeapi.get("/pokemon/no-existe").mock(
        return_value=httpx.Response(404, text="Not Found")
    )
    fake_openai = _fake_openai_client(content="no debería usarse")
    monkeypatch.setattr("app.services.llm.AsyncOpenAI", lambda **kwargs: fake_openai)

    response = await client.post("/pokemon/no-existe/analysis")

    assert response.status_code == 404
    fake_openai.chat.completions.create.assert_not_awaited()


async def test_post_analysis_llm_timeout(client, mocked_pokeapi, monkeypatch):
    mocked_pokeapi.get("/pokemon/pikachu").mock(
        return_value=httpx.Response(200, json=RAW_PIKACHU)
    )
    fake_request = httpx.Request("POST", "https://api.openai.com/v1/chat/completions")
    fake_openai = _fake_openai_client(side_effect=APITimeoutError(fake_request))
    monkeypatch.setattr("app.services.llm.AsyncOpenAI", lambda **kwargs: fake_openai)

    response = await client.post("/pokemon/pikachu/analysis")

    assert response.status_code == 502
    assert "LLM" in response.json()["detail"]
