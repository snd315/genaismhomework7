from __future__ import annotations

from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class BaseJsonModel(BaseModel):
    model_config = ConfigDict(extra="forbid")

    def to_dict(self) -> dict[str, Any]:
        return self.model_dump(mode="json")

    def to_json_str(self, indent: int = 2) -> str:
        return self.model_dump_json(indent=indent)


class StyleProfile(BaseJsonModel):
    speaker_name: str | None = None
    tone: list[str]
    pacing: str
    sentence_style: list[str]
    framing_patterns: list[str]
    filler_usage: str
    audience_relationship: str
    humor_style: str
    signature_moves: list[str]
    dos_for_narration: list[str]
    donts_for_narration: list[str]
    evidence_quotes: list[str]
    generated_from: dict[str, Any]


class SlideDescriptionEntry(BaseJsonModel):
    slide_number: int
    image_path: str
    title_guess: str
    raw_visible_text: list[str]
    description: str
    bullet_points: list[str]
    visual_elements: list[str]
    speaker_intent_guess: str
    connection_to_prior_slides: str
    needs_from_prior_context: list[str]


class SlideDescriptionDocument(BaseJsonModel):
    source_pdf: str
    generated_at: str
    slides: list[SlideDescriptionEntry] = Field(default_factory=list)


class PremiseDocument(BaseJsonModel):
    thesis: str
    scope: str
    learning_objectives: list[str]
    target_audience: str
    prerequisites: list[str]
    central_questions: list[str]
    key_takeaways: list[str]


class ArcPhase(BaseJsonModel):
    phase_name: str
    purpose: str
    slides_covered: list[int]
    how_it_builds_on_prior: str


class ArcDocument(BaseJsonModel):
    overall_flow_summary: str
    phases: list[ArcPhase]
    narrative_rules: list[str]


class SlideNarrationEntry(BaseJsonModel):
    slide_number: int
    image_path: str
    description: str
    narration: str
    estimated_duration_seconds: float
    is_title_slide: bool


class SlideNarrationDocument(BaseJsonModel):
    source_pdf: str
    generated_at: str
    slides: list[SlideNarrationEntry] = Field(default_factory=list)
