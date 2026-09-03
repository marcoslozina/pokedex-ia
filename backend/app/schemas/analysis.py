from pydantic import BaseModel, Field


class AnalysisResponse(BaseModel):
    name: str
    analysis: str


class StructuredAnalysis(BaseModel):
    """Contrato que le pedimos al LLM que respete — se lo pasamos tal cual
    como `response_format` a `client.chat.completions.parse` (structured
    outputs), así el proveedor garantiza el schema en vez de que nosotros
    tengamos que parsear/validar texto libre después."""

    resumen: str = Field(description="2-3 oraciones resumiendo al Pokémon y su estilo de juego")
    rol_competitivo: str = Field(
        description="Rol competitivo probable según sus stats (ej: sweeper, tank, support)"
    )
    curiosidad: str = Field(description="Una curiosidad breve sobre el Pokémon")


class StructuredAnalysisResponse(BaseModel):
    name: str
    analysis: StructuredAnalysis
