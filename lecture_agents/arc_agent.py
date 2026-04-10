from __future__ import annotations

from pathlib import Path

from openai import OpenAI

from lecture_agents.config import settings
from lecture_agents.models import ArcDocument, PremiseDocument, SlideDescriptionDocument
from lecture_agents.utils import extract_json_object, read_json, write_json


def build_arc(
    premise_path: str | Path,
    slide_description_path: str | Path,
    output_path: str | Path,
) -> ArcDocument:
    premise = PremiseDocument.model_validate(read_json(premise_path))
    slides = SlideDescriptionDocument.model_validate(read_json(slide_description_path))
    prompt = f"""
Create a narrative arc for the lecture. Return JSON only.

Identify:
- major phases of the lecture
- the purpose of each phase
- what slide numbers each phase covers
- how each phase builds on prior phases
- coherence rules for narration

Fields:
- overall_flow_summary
- phases: [{{phase_name, purpose, slides_covered, how_it_builds_on_prior}}]
- narrative_rules (list)

Premise:
{premise.to_dict()}

Slide descriptions:
{slides.to_dict()}
"""
    client = OpenAI(api_key=settings.openai_api_key)
    resp = client.responses.create(model=settings.openai_text_model, input=prompt)
    arc = ArcDocument.model_validate(extract_json_object(resp.output_text))
    write_json(output_path, arc.to_dict())
    return arc
