from pydantic import BaseModel


class PokemonStats(BaseModel):
    hp: int
    attack: int
    defense: int
    special_attack: int
    special_defense: int
    speed: int


class PokemonResponse(BaseModel):
    id: int
    name: str
    sprite: str | None
    types: list[str]
    abilities: list[str]
    stats: PokemonStats
