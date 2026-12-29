from pydantic import (
    BaseModel,
    Field,
    field_validator,
)


class EvidenceEvaluation(BaseModel):

    sufficient: bool = Field(
        description=(
            "Whether the available evidence satisfies "
            "the research completion criteria."
        )
    )

    quality_score: float = Field(
        ge=0.0,
        le=1.0,
        description=(
            "Overall evidence quality score between "
            "0.0 and 1.0. For example, 95% = 0.95. "
            "Never return values between 1 and 100."
        ),
    )

    evidence_gaps: list[str] = Field(
        default_factory=list,
        description="Important missing information.",
    )

    follow_up_queries: list[str] = Field(
        default_factory=list,
        description=(
            "Search queries needed to close evidence gaps."
        ),
    )

    reasoning: str = Field(
        description="Concise explanation of the assessment."
    )

    @field_validator("quality_score", mode="before")
    @classmethod
    def normalise_quality_score(cls, value):
        """
        Convert percentage scores into decimal scores.

        Examples:
            95   -> 0.95
            80   -> 0.80
            0.85 -> 0.85
            100  -> 1.0
        """

        if isinstance(value, bool):
            raise ValueError(
                "quality_score must be numeric."
            )

        try:
            score = float(value)
        except (TypeError, ValueError):
            raise ValueError(
                "quality_score must be numeric."
            ) from None

        if 1.0 < score <= 100.0:
            score = score / 100.0

        return score




# from pydantic import BaseModel, Field


# class EvidenceEvaluation(BaseModel):

#     sufficient: bool = Field(
#         description=(
#             "Whether the available evidence satisfies "
#             "the research completion criteria."
#         )
#     )

#     quality_score: float = Field(
#         ge=0.0,
#         le=1.0,
#         description="Overall evidence quality score.",
#     )

#     evidence_gaps: list[str] = Field(
#         default_factory=list,
#         description="Important missing information.",
#     )

#     follow_up_queries: list[str] = Field(
#         default_factory=list,
#         description="Search queries needed to close evidence gaps.",
#     )

#     reasoning: str = Field(
#         description="Concise explanation of the assessment."
#     )