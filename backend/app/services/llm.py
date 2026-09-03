import json
from collections.abc import AsyncGenerator

from openai import APITimeoutError, AsyncOpenAI, AsyncStream, OpenAIError
from openai.types.chat import ChatCompletionChunk

from app.core.config import settings
from app.core.exceptions import ExternalServiceError
from app.schemas.analysis import StructuredAnalysis
from app.schemas.pokemon import PokemonResponse

SYSTEM_PROMPT = (
    "Sos un analista competitivo de Pokémon. Te paso los datos de un Pokémon y "
    "escribís un análisis corto (2-3 párrafos, en español) cubriendo: su rol "
    "competitivo probable según sus stats, contra qué tipos tiene ventaja o "
    "desventaja, y una curiosidad breve. No inventes datos que no te di."
)

SYSTEM_PROMPT_STRUCTURED = (
    "Sos un analista competitivo de Pokémon. Te paso los datos de un Pokémon y "
    "completás el schema pedido en español. No inventes datos que no te di."
)


def _build_user_prompt(pokemon: PokemonResponse) -> str:
    s = pokemon.stats
    return (
        f"Pokémon: {pokemon.name} (#{pokemon.id})\n"
        f"Tipos: {', '.join(pokemon.types)}\n"
        f"Habilidades: {', '.join(pokemon.abilities)}\n"
        f"Stats base: HP {s.hp}, Ataque {s.attack}, Defensa {s.defense}, "
        f"Ataque especial {s.special_attack}, Defensa especial {s.special_defense}, "
        f"Velocidad {s.speed}"
    )


async def generate_analysis(pokemon: PokemonResponse) -> str:
    # Todo lo que puede fallar por config/red/proveedor (credenciales faltantes,
    # timeout, rate limit, 5xx del proveedor) vive adentro del try: OpenAIError es
    # la base de TODAS esas excepciones, incluida la de "falta la API key", que no
    # es un APIError sino un error de configuración del cliente en sí.
    try:
        client = AsyncOpenAI(api_key=settings.openai_api_key, timeout=settings.llm_timeout_seconds)
        response = await client.chat.completions.create(
            model=settings.llm_model,
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": _build_user_prompt(pokemon)},
            ],
        )
    except APITimeoutError as exc:
        raise ExternalServiceError("LLM", "timeout") from exc
    except OpenAIError as exc:
        raise ExternalServiceError("LLM", str(exc)) from exc

    return response.choices[0].message.content or ""


async def generate_structured_analysis(pokemon: PokemonResponse) -> StructuredAnalysis:
    # A diferencia de generate_analysis, acá NO parseamos texto libre a mano —
    # le pasamos el schema de Pydantic directo como response_format y el
    # proveedor garantiza que la respuesta lo cumple (structured outputs).
    # Nada de regex ni json.loads con try/except cruzando los dedos.
    try:
        client = AsyncOpenAI(api_key=settings.openai_api_key, timeout=settings.llm_timeout_seconds)
        completion = await client.chat.completions.parse(
            model=settings.llm_model,
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT_STRUCTURED},
                {"role": "user", "content": _build_user_prompt(pokemon)},
            ],
            response_format=StructuredAnalysis,
        )
    except APITimeoutError as exc:
        raise ExternalServiceError("LLM", "timeout") from exc
    except OpenAIError as exc:
        raise ExternalServiceError("LLM", str(exc)) from exc

    parsed = completion.choices[0].message.parsed
    if parsed is None:
        # El proveedor rechazó completar el schema (ej: refusal por contenido).
        # No es un error de red/config — es una respuesta válida que no
        # cumple lo que pedimos, y la tratamos como falla del proveedor igual.
        raise ExternalServiceError("LLM", "no se pudo generar una respuesta estructurada")
    return parsed


async def start_stream(pokemon: PokemonResponse) -> AsyncStream[ChatCompletionChunk]:
    """Abre la conexión de streaming con el LLM, sin consumirla todavía.

    Separado de `iter_stream_chunks` a propósito: acá es donde un error de
    config/red (credenciales, timeout, conexión rechazada) todavía puede
    traducirse a un status code HTTP normal en el router. Una vez que el
    stream arranca a mandar chunks, el 200 OK ya salió por el cable — un
    error a mitad de camino ya no puede cambiar el status code.
    """
    try:
        client = AsyncOpenAI(api_key=settings.openai_api_key, timeout=settings.llm_timeout_seconds)
        return await client.chat.completions.create(
            model=settings.llm_model,
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": _build_user_prompt(pokemon)},
            ],
            stream=True,
        )
    except APITimeoutError as exc:
        raise ExternalServiceError("LLM", "timeout") from exc
    except OpenAIError as exc:
        raise ExternalServiceError("LLM", str(exc)) from exc


async def iter_stream_chunks(stream: AsyncStream[ChatCompletionChunk]) -> AsyncGenerator[str, None]:
    """Formatea el stream ya abierto como eventos SSE (`data: {...}\\n\\n`).

    Un error ACÁ (a mitad del streaming) no puede levantarse como excepción
    HTTP normal — los headers 200 ya se mandaron. Se manda como un evento SSE
    de error dentro del stream mismo, y el cliente decide qué hacer con eso.
    """
    try:
        async for chunk in stream:
            delta = chunk.choices[0].delta.content
            if delta:
                yield f"data: {json.dumps({'delta': delta})}\n\n"
        yield "data: [DONE]\n\n"
    except OpenAIError as exc:
        yield f"data: {json.dumps({'error': str(exc)})}\n\n"
