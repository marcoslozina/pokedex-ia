from unittest.mock import AsyncMock, MagicMock

import httpx

from app.schemas.analysis import StructuredAnalysis
from tests.conftest import RAW_PIKACHU


def _fake_openai_parse_client(parsed: StructuredAnalysis | None):
    message = MagicMock(parsed=parsed)
    completion = MagicMock(choices=[MagicMock(message=message)])
    client = MagicMock()
    client.chat.completions.parse = AsyncMock(return_value=completion)
    return client


async def test_structured_analysis_success(client, mocked_pokeapi, monkeypatch):
    mocked_pokeapi.get("/pokemon/pikachu").mock(return_value=httpx.Response(200, json=RAW_PIKACHU))
    parsed = StructuredAnalysis(
        resumen="Pikachu es rápido pero frágil.",
        rol_competitivo="sweeper eléctrico",
        curiosidad="Es la mascota de la franquicia.",
    )
    fake_openai = _fake_openai_parse_client(parsed)
    monkeypatch.setattr("app.services.llm.AsyncOpenAI", lambda **kwargs: fake_openai)

    response = await client.post("/pokemon/pikachu/analysis/structured")

    assert response.status_code == 200
    body = response.json()
    assert body["name"] == "pikachu"
    assert body["analysis"] == {
        "resumen": "Pikachu es rápido pero frágil.",
        "rol_competitivo": "sweeper eléctrico",
        "curiosidad": "Es la mascota de la franquicia.",
    }
    fake_openai.chat.completions.parse.assert_awaited_once()


async def test_structured_analysis_not_found_never_calls_llm(client, mocked_pokeapi, monkeypatch):
    mocked_pokeapi.get("/pokemon/no-existe").mock(
        return_value=httpx.Response(404, text="Not Found")
    )
    fake_openai = _fake_openai_parse_client(parsed=None)
    monkeypatch.setattr("app.services.llm.AsyncOpenAI", lambda **kwargs: fake_openai)

    response = await client.post("/pokemon/no-existe/analysis/structured")

    assert response.status_code == 404
    fake_openai.chat.completions.parse.assert_not_awaited()


async def test_structured_analysis_refusal_becomes_502(client, mocked_pokeapi, monkeypatch):
    # El proveedor puede devolver una respuesta 200 válida que igual no
    # cumple el schema pedido (refusal). No es un error de red/config, pero
    # lo tratamos igual como falla del proveedor — no tenemos nada útil que
    # devolver si el structured output vino vacío.
    mocked_pokeapi.get("/pokemon/pikachu").mock(return_value=httpx.Response(200, json=RAW_PIKACHU))
    fake_openai = _fake_openai_parse_client(parsed=None)
    monkeypatch.setattr("app.services.llm.AsyncOpenAI", lambda **kwargs: fake_openai)

    response = await client.post("/pokemon/pikachu/analysis/structured")

    assert response.status_code == 502
