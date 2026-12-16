from typing import Annotated, Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator

from .catalog import CATEGORIES
from .config import MAX_ENTITIES, MAX_RESTORE_TEXT, MAX_TEXT

Profile = Literal["general", "personal", "financial", "healthcare", "business"]
Transform = Literal["placeholder", "mask", "redact", "keep"]
Decision = Literal["accepted", "ignored"]
Confidence = Annotated[float, Field(ge=0, le=1)]
Text = Annotated[str, Field(max_length=MAX_TEXT, min_length=1)]


class Input(BaseModel):
    model_config = ConfigDict(extra="forbid")


class TextInput(Input):
    text: Text

    @field_validator("text")
    @classmethod
    def valid_text(cls, value: str) -> str:
        if not value.strip() or any(0xD800 <= ord(c) <= 0xDFFF for c in value):
            raise ValueError("Enter valid, non-blank text.")
        return value


class AnalyzeInput(TextInput):
    profile: Profile = "general"
    categories: list[str] | None = Field(default=None, max_length=len(CATEGORIES))
    threshold: Confidence = 0.4
    default_transform: Transform = "placeholder"

    @field_validator("categories")
    @classmethod
    def known_categories(cls, values: list[str] | None) -> list[str] | None:
        if values is not None and set(values) - CATEGORIES.keys():
            raise ValueError("Unsupported entity category.")
        return values


class RestoreInput(TextInput):
    text: Annotated[str, Field(max_length=MAX_RESTORE_TEXT, min_length=1)]


class Review(Input):
    entity: str
    start: int = Field(ge=0, le=MAX_TEXT)
    end: int = Field(ge=1, le=MAX_TEXT)
    decision: Decision = "accepted"
    transform: Transform = "placeholder"

    @field_validator("entity")
    @classmethod
    def known_entity(cls, value: str) -> str:
        if value not in CATEGORIES:
            raise ValueError("Unsupported entity category.")
        return value


class Detection(Review):
    confidence: Confidence
    value: str
    source: Literal["engine", "manual"] = "engine"


class SanitizeInput(TextInput):
    profile: Profile = "general"
    reviews: list[Review] = Field(max_length=MAX_ENTITIES)


class Score(BaseModel):
    score: int
    level: Literal["Low", "Moderate", "High", "Critical"]
    count: int
    high_count: int
    categories: list[str]
    explanation: str


class AnalyzeOutput(BaseModel):
    detections: list[Detection]
    exposure: Score


class SanitizeOutput(BaseModel):
    text: str
    before: Score
    after: Score


class RestoreOutput(BaseModel):
    text: str
    restored: int
    warnings: list[str]


class SessionOutput(BaseModel):
    session: UUID


class ExtractOutput(BaseModel):
    text: str
    warnings: list[str]


class CategoryOutput(BaseModel):
    id: str
    label: str
    token: str
    group: str
    weight: int
    risk: str


class ProfileOutput(BaseModel):
    id: Profile
    label: str
    description: str
    weights: dict[str, float]
    categories: list[str]
    threshold: float


class CatalogOutput(BaseModel):
    categories: list[CategoryOutput]
    profiles: list[ProfileOutput]
    max_text: int
    max_restore_text: int
    max_upload: int


class Status(BaseModel):
    status: Literal["ok", "ready", "unavailable"]
    local_processing: bool
