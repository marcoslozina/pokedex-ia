import httpx

from app.core.cache import TTLCache
from app.core.config import settings
from app.core.exceptions import ExternalServiceError, PokemonNotFoundError
from app.schemas.pokemon import PokemonResponse, PokemonStats

# Cache a nivel módulo: mismo Pokémon pedido dos veces dentro del TTL no vuelve
# a pegarle a PokeAPI. Los tests resetean esto entre corridas (ver conftest.py)
# para no arrastrar estado de un test a otro.
_cache: TTLCache[PokemonResponse] = TTLCache(ttl_seconds=settings.pokeapi_cache_ttl_seconds)

# PokeAPI usa guiones en nombres de stat compuestos ("special-attack"); nuestro
# contrato usa snake_case ("special_attack") porque así lo definimos en ENUNCIADO.md.
_STAT_NAME_MAP = {
    "hp": "hp",
    "attack": "attack",
    "defense": "defense",
    "special-attack": "special_attack",
    "special-defense": "special_defense",
    "speed": "speed",
}


def _reshape(raw: dict) -> PokemonResponse:
    stats_by_name = {
        _STAT_NAME_MAP[s["stat"]["name"]]: s["base_stat"]
        for s in raw["stats"]
        if s["stat"]["name"] in _STAT_NAME_MAP
    }
    return PokemonResponse(
        id=raw["id"],
        name=raw["name"],
        sprite=raw.get("sprites", {}).get("front_default"),
        types=[t["type"]["name"] for t in raw["types"]],
        abilities=[a["ability"]["name"] for a in raw["abilities"]],
        stats=PokemonStats(**stats_by_name),
    )


async def get_pokemon(name: str) -> PokemonResponse:
    key = name.lower()
    cached = _cache.get(key)
    if cached is not None:
        return cached

    url = f"{settings.pokeapi_base_url}/pokemon/{key}"

    try:
        async with httpx.AsyncClient(timeout=settings.pokeapi_timeout_seconds) as client:
            response = await client.get(url)
    except httpx.TimeoutException as exc:
        raise ExternalServiceError("PokeAPI", "timeout") from exc
    except httpx.HTTPError as exc:
        raise ExternalServiceError("PokeAPI", str(exc)) from exc

    if response.status_code == 404:
        raise PokemonNotFoundError(name)
    if response.status_code >= 500:
        raise ExternalServiceError("PokeAPI", f"upstream returned {response.status_code}")

    result = _reshape(response.json())
    _cache.set(key, result)
    return result
