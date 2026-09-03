from fastapi import APIRouter, HTTPException

from app.core.exceptions import ExternalServiceError, PokemonNotFoundError
from app.schemas.analysis import AnalysisResponse
from app.schemas.pokemon import PokemonResponse
from app.services import llm, pokeapi

router = APIRouter(prefix="/pokemon", tags=["pokemon"])


@router.get("/{name}", response_model=PokemonResponse)
async def get_pokemon(name: str) -> PokemonResponse:
    try:
        return await pokeapi.get_pokemon(name)
    except PokemonNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ExternalServiceError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc


@router.post("/{name}/analysis", response_model=AnalysisResponse)
async def post_pokemon_analysis(name: str) -> AnalysisResponse:
    # Resolvemos el Pokémon nosotros mismos — no confiamos en que el frontend
    # nos mande sus datos, así el 404 sale ANTES de gastar un solo token del LLM.
    try:
        pokemon = await pokeapi.get_pokemon(name)
    except PokemonNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ExternalServiceError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc

    try:
        analysis = await llm.generate_analysis(pokemon)
    except ExternalServiceError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc

    return AnalysisResponse(name=pokemon.name, analysis=analysis)
