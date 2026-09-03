from pydantic import BaseModel


class AnalysisResponse(BaseModel):
    name: str
    analysis: str
