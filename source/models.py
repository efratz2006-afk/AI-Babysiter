from typing import Literal, Optional
from pydantic import BaseModel, Field


class EvaluationResult(BaseModel):
    patience_level: Literal["High", "Medium", "Low"] = Field(
        description="The babysitter's patience level based on their response."
    )
    approach: str = Field(
        description="Short 1-3 word label of the babysitter's childcare approach."
    )


class BabysitterProfile(BaseModel):
    name: str = Field(description="Babysitter full name or first name.")
    city: str = Field(description="City where the babysitter can work.")
    available_days: list[str] = Field(
        default_factory=list,
        description="Available days of the week (e.g. Sunday, Tuesday, Thursday).",
    )
    available_hours: str = Field(
        description="Preferred time windows (e.g. evenings 17:00-23:00, Shabbat nights)."
    )
    extra_details: str = Field(
        default="",
        description="Additional structured details (e.g. driving license, CPR, age groups).",
    )
    free_text_bio: str = Field(
        description="Free-text description of experience, personality, patience, and childcare style."
    )
    evaluation: Optional[EvaluationResult] = Field(
        default=None,
        description="Optional crisis-response evaluation if available.",
    )


class ParentSearchRequest(BaseModel):
    city: str
    required_day: Optional[str] = None
    required_hours_hint: Optional[str] = None
    preferences_text: str = Field(description="Free text describing what matters to the parent.")
    top_k: int = Field(default=5, ge=1, le=20)
