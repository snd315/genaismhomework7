from __future__ import annotations

from pathlib import Path

from openai import OpenAI
from tqdm import tqdm

from lecture_agents.config import settings
from lecture_agents.models import SlideDescriptionDocument, SlideDescriptionEntry
from lecture_agents.utils import image_to_data_url, parse_model_json, utc_timestamp_string, write_json


def generate_slide_descriptions(
    source_pdf: str | Path,
    slide_image_paths: list[Path],
    output_path: str | Path,
) -> SlideDescriptionDocument:
    client = OpenAI(api_key=settings.openai_api_key)
    entries: list[SlideDescriptionEntry] = []

    for i, image_path in enumerate(tqdm(slide_image_paths, desc="Describing slides"), start=1):
        prior_context = [e.to_dict() for e in entries]
        prompt = f"""
You are generating a structured description of one lecture slide.
Ground every claim in visible slide content where possible.
Use previous slide descriptions only for continuity and lecture flow.
Do not invent charts, labels, or text that are not visible.
Return JSON only.

Current slide number: {i}
Expected JSON fields:
- slide_number
- image_path
- title_guess
- raw_visible_text (list)
- description
- bullet_points (list)
- visual_elements (list)
- speaker_intent_guess
- connection_to_prior_slides
- needs_from_prior_context (list)

Previous slide descriptions (JSON array):
{prior_context}
"""
        resp = client.responses.create(
            model=settings.openai_vision_model,
            input=[
                {
                    "role": "user",
                    "content": [
                        {"type": "input_text", "text": prompt},
                        {"type": "input_image", "image_url": image_to_data_url(image_path)},
                    ],
                }
            ],
        )
        data = parse_model_json(resp.output_text, client, settings.openai_text_model)
        data["slide_number"] = i
        data["image_path"] = str(image_path)
        entry = SlideDescriptionEntry.model_validate(data)
        entries.append(entry)

    doc = SlideDescriptionDocument(
        source_pdf=str(source_pdf),
        generated_at=utc_timestamp_string(),
        slides=entries,
    )
    write_json(output_path, doc.to_dict())
    return doc
