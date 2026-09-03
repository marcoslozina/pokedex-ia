import json
from unittest.mock import AsyncMock, MagicMock

import httpx
from openai import APITimeoutError

from tests.conftest import RAW_PIKACHU


class _FakeChunk:
    def __init__(self, content: str | None):
        self.choices = [MagicMock(delta=MagicMock(content=content))]


async def _fake_stream(parts: list[str]):
    for part in parts:
        yield _FakeChunk(part)


def _fake_streaming_openai_client(parts: list[str]):
    client = MagicMock()
    client.chat.completions.create = AsyncMock(return_value=_fake_stream(parts))
    return client


def _parse_sse_frames(body: str) -> list[dict | str]:
    frames = []
    for raw in body.strip().split("\n\n"):
        if not raw:
            continue
        payload = raw.removeprefix("data: ")
        frames.append(payload if payload == "[DONE]" else json.loads(payload))
    return frames


async def test_stream_analysis_success(client, mocked_pokeapi, monkeypatch):
    mocked_pokeapi.get("/pokemon/pikachu").mock(return_value=httpx.Response(200, json=RAW_PIKACHU))
    fake_openai = _fake_streaming_openai_client(["Pika", "chu es rápido pero frágil."])
    monkeypatch.setattr("app.services.llm.AsyncOpenAI", lambda **kwargs: fake_openai)

    response = await client.post("/pokemon/pikachu/analysis/stream")

    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/event-stream")

    frames = _parse_sse_frames(response.text)
    assert frames[0] == {"delta": "Pika"}
    assert frames[1] == {"delta": "chu es rápido pero frágil."}
    assert frames[-1] == "[DONE]"


async def test_stream_analysis_not_found_never_opens_the_stream(
    client, mocked_pokeapi, monkeypatch
):
    mocked_pokeapi.get("/pokemon/no-existe").mock(
        return_value=httpx.Response(404, text="Not Found")
    )
    fake_openai = _fake_streaming_openai_client(["no debería usarse"])
    monkeypatch.setattr("app.services.llm.AsyncOpenAI", lambda **kwargs: fake_openai)

    response = await client.post("/pokemon/no-existe/analysis/stream")

    assert response.status_code == 404
    fake_openai.chat.completions.create.assert_not_awaited()


async def test_stream_analysis_preflight_llm_error_returns_502_not_a_broken_200(
    client, mocked_pokeapi, monkeypatch
):
    # Este es el gotcha que documentamos en llm.py: un error ANTES de que
    # arranque el streaming todavía tiene que traducirse a un status code
    # HTTP real, no a un 200 con un stream vacío o roto.
    mocked_pokeapi.get("/pokemon/pikachu").mock(return_value=httpx.Response(200, json=RAW_PIKACHU))
    fake_request = httpx.Request("POST", "https://api.openai.com/v1/chat/completions")
    fake_openai = MagicMock()
    fake_openai.chat.completions.create = AsyncMock(side_effect=APITimeoutError(fake_request))
    monkeypatch.setattr("app.services.llm.AsyncOpenAI", lambda **kwargs: fake_openai)

    response = await client.post("/pokemon/pikachu/analysis/stream")

    assert response.status_code == 502
    assert "LLM" in response.json()["detail"]


async def test_stream_analysis_mid_stream_error_becomes_an_sse_error_event(
    client, mocked_pokeapi, monkeypatch
):
    # Acá el error pasa DESPUÉS de que el 200 y el primer chunk ya salieron —
    # no hay forma de cambiar el status code, así que viaja como un evento
    # SSE de error dentro del stream mismo.
    mocked_pokeapi.get("/pokemon/pikachu").mock(return_value=httpx.Response(200, json=RAW_PIKACHU))

    async def _flaky_stream():
        yield _FakeChunk("Pika")
        raise APITimeoutError(httpx.Request("POST", "https://api.openai.com/v1/chat/completions"))

    fake_openai = MagicMock()
    fake_openai.chat.completions.create = AsyncMock(return_value=_flaky_stream())
    monkeypatch.setattr("app.services.llm.AsyncOpenAI", lambda **kwargs: fake_openai)

    response = await client.post("/pokemon/pikachu/analysis/stream")

    assert response.status_code == 200
    frames = _parse_sse_frames(response.text)
    assert frames[0] == {"delta": "Pika"}
    assert isinstance(frames[1], dict) and "error" in frames[1]
