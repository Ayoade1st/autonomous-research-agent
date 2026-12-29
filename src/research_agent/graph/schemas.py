from pydantic import BaseModel, Field, field_validator


class EvidenceEvaluation(BaseModel):
    sufficient: bool = False
    quality_score: float = Field(default=0, ge=0, le=1)
    evidence_gaps: list[str] = Field(default_factory=list)
    follow_up_queries: list[str] = Field(default_factory=list)
    reasoning: str = ""

    @field_validator("quality_score", mode="before")
    @classmethod
    def normalize_score(cls, value):
        if isinstance(value, bool):
            raise ValueError("Score must be numeric")
        number = float(value)
        if 1 < number <= 100:
            number /= 100
        return number
