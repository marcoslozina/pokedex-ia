from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import settings
from app.routers import pokemon

app = FastAPI(title="Pokedex IA")

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(pokemon.router)


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}
