from __future__ import annotations

from pathlib import Path

from openai import OpenAI

from lecture_agents.config import settings
from lecture_agents.models import PremiseDocument, SlideDescriptionDocument
from lecture_agents.utils import extract_json_object, read_json, write_json


def infer_premise(slide_description_path: str | Path, output_path: str | Path) -> PremiseDocument:
    slide_doc = SlideDescriptionDocument.model_validate(read_json(slide_description_path))
    prompt = f"""
Infer the lecture premise from slide descriptions.
Keep it concise and assignment-oriented. Return JSON only.

Fields:
- thesis
- scope
- learning_objectives (list)
- target_audience
- prerequisites (list)
- central_questions (list)
- key_takeaways (list)

Slide descriptions:
{slide_doc.to_dict()}
"""
    client = OpenAI(api_key=settings.openai_api_key)
    resp = client.responses.create(model=settings.openai_text_model, input=prompt)
    premise = PremiseDocument.model_validate(extract_json_object(resp.output_text))
    write_json(output_path, premise.to_dict())
    return premise
