from openai import APITimeoutError, AsyncOpenAI, OpenAIError

from app.core.config import settings
from app.core.exceptions import ExternalServiceError
from app.schemas.pokemon import PokemonResponse

SYSTEM_PROMPT = (
    "Sos un analista competitivo de Pokémon. Te paso los datos de un Pokémon y "
    "escribís un análisis corto (2-3 párrafos, en español) cubriendo: su rol "
    "competitivo probable según sus stats, contra qué tipos tiene ventaja o "
    "desventaja, y una curiosidad breve. No inventes datos que no te di."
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
