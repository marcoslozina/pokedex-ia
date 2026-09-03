class PokemonNotFoundError(Exception):
    """El Pokémon pedido no existe en PokeAPI."""

    def __init__(self, name: str):
        self.name = name
        super().__init__(f"Pokemon '{name}' not found")


class ExternalServiceError(Exception):
    """PokeAPI o el proveedor de LLM no respondieron como se esperaba (timeout, 5xx, etc)."""

    def __init__(self, service: str, detail: str):
        self.service = service
        self.detail = detail
        super().__init__(f"{service} error: {detail}")
