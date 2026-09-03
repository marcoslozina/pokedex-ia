from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse

from app.core.exceptions import ExternalServiceError, PokemonNotFoundError
from app.core.rate_limit import enforce_analysis_rate_limit
from app.schemas.analysis import AnalysisResponse, StructuredAnalysisResponse
from app.schemas.pokemon import PokemonResponse
from app.services import llm, pokeapi

router = APIRouter(prefix="/pokemon", tags=["pokemon"])


async def _resolve_pokemon_or_404(name: str) -> PokemonResponse:
    # Compartido por los cuatro endpoints de abajo: resolvemos el Pokémon
    # nosotros mismos (no confiamos en que el frontend nos mande sus datos),
    # así el 404 sale ANTES de gastar un solo token del LLM.
    try:
        return await pokeapi.get_pokemon(name)
    except PokemonNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ExternalServiceError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc


@router.get("/{name}", response_model=PokemonResponse)
async def get_pokemon(name: str) -> PokemonResponse:
    return await _resolve_pokemon_or_404(name)


@router.post(
    "/{name}/analysis",
    response_model=AnalysisResponse,
    dependencies=[Depends(enforce_analysis_rate_limit)],
)
async def post_pokemon_analysis(name: str) -> AnalysisResponse:
    pokemon = await _resolve_pokemon_or_404(name)

    try:
        analysis = await llm.generate_analysis(pokemon)
    except ExternalServiceError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc

    return AnalysisResponse(name=pokemon.name, analysis=analysis)


@router.post(
    "/{name}/analysis/structured",
    response_model=StructuredAnalysisResponse,
    dependencies=[Depends(enforce_analysis_rate_limit)],
)
async def post_pokemon_analysis_structured(name: str) -> StructuredAnalysisResponse:
    pokemon = await _resolve_pokemon_or_404(name)

    try:
        analysis = await llm.generate_structured_analysis(pokemon)
    except ExternalServiceError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc

    return StructuredAnalysisResponse(name=pokemon.name, analysis=analysis)


@router.post(
    "/{name}/analysis/stream",
    dependencies=[Depends(enforce_analysis_rate_limit)],
)
async def post_pokemon_analysis_stream(name: str) -> StreamingResponse:
    # Mismo pre-flight que los otros: el 404 y los errores de conexión al LLM
    # salen ANTES de comprometernos a un 200 + StreamingResponse.
    pokemon = await _resolve_pokemon_or_404(name)

    try:
        stream = await llm.start_stream(pokemon)
    except ExternalServiceError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc

    return StreamingResponse(llm.iter_stream_chunks(stream), media_type="text/event-stream")
