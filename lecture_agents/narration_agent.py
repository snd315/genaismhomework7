from __future__ import annotations

from pathlib import Path

from openai import OpenAI
from tqdm import tqdm

from lecture_agents.config import settings
from lecture_agents.models import (
    ArcDocument,
    PremiseDocument,
    SlideDescriptionDocument,
    SlideNarrationDocument,
    SlideNarrationEntry,
    StyleProfile,
)
from lecture_agents.utils import (
    estimate_speech_duration,
    image_to_data_url,
    parse_model_json,
    read_json,
    utc_timestamp_string,
    write_json,
)


def generate_narration(
    source_pdf: str | Path,
    style_path: str | Path,
    premise_path: str | Path,
    arc_path: str | Path,
    slide_description_path: str | Path,
    output_path: str | Path,
) -> SlideNarrationDocument:
    style = StyleProfile.model_validate(read_json(style_path))
    premise = PremiseDocument.model_validate(read_json(premise_path))
    arc = ArcDocument.model_validate(read_json(arc_path))
    slide_doc = SlideDescriptionDocument.model_validate(read_json(slide_description_path))

    client = OpenAI(api_key=settings.openai_api_key)
    entries: list[SlideNarrationEntry] = []

    for slide in tqdm(slide_doc.slides, desc="Generating narrations"):
        prior_narrations = [e.to_dict() for e in entries]
        is_title_guess = slide.slide_number == 1 or "title" in slide.title_guess.lower()
        prompt = f"""
Generate spoken lecture narration for one slide. Return JSON only.

Requirements:
- Use style profile faithfully but do not caricature.
- Use premise and arc for coherence.
- Use prior narrations for continuity.
- Sound like a real lecture voiceover.
- Prohibit generic filler.
- Avoid repeating the exact same structure every slide.
- Keep length practical for narration.

Special title-slide rule:
- If is_title_slide is true, speaker introduces themselves and briefly summarizes the lecture topic.

Output fields:
- slide_number
- image_path
- description
- narration
- estimated_duration_seconds
- is_title_slide

Current slide:
{slide.to_dict()}

Title-slide hint: {is_title_guess}

Style:
{style.to_dict()}

Premise:
{premise.to_dict()}

Arc:
{arc.to_dict()}

Prior narrations:
{prior_narrations}
"""
        resp = client.responses.create(
            model=settings.openai_vision_model,
            input=[
                {
                    "role": "user",
                    "content": [
                        {"type": "input_text", "text": prompt},
                        {"type": "input_image", "image_url": image_to_data_url(slide.image_path)},
                    ],
                }
            ],
        )
        data = parse_model_json(resp.output_text, client, settings.openai_text_model)
        data["slide_number"] = slide.slide_number
        data["image_path"] = slide.image_path
        data["description"] = slide.description
        if not data.get("estimated_duration_seconds"):
            data["estimated_duration_seconds"] = estimate_speech_duration(data.get("narration", ""))
        entry = SlideNarrationEntry.model_validate(data)
        entries.append(entry)

    out_doc = SlideNarrationDocument(
        source_pdf=str(source_pdf),
        generated_at=utc_timestamp_string(),
        slides=entries,
    )
    write_json(output_path, out_doc.to_dict())
    return out_doc
