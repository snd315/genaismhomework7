from __future__ import annotations

import logging
from pathlib import Path

from openai import OpenAI

from lecture_agents.config import settings
from lecture_agents.models import StyleProfile
from lecture_agents.utils import extract_json_object, read_json, read_text, write_json

logger = logging.getLogger(__name__)


def _truncate_transcript(text: str, max_chars: int = 30000) -> str:
    if len(text) <= max_chars:
        return text
    front = text[: max_chars // 2]
    back = text[-max_chars // 2 :]
    return f"{front}\n\n...[TRUNCATED FOR LENGTH]...\n\n{back}"


def infer_style_from_transcript(
    transcript_path: str | Path,
    style_output_path: str | Path = "style.json",
    reuse: bool = False,
) -> StyleProfile:
    style_output_path = Path(style_output_path)
    if reuse and style_output_path.exists():
        logger.info("Reusing existing style profile at %s", style_output_path)
        return StyleProfile.model_validate(read_json(style_output_path))

    transcript_text = read_text(transcript_path)
    clipped = _truncate_transcript(transcript_text)

    prompt = f"""
You are extracting a lecturer speaking style profile for narration generation.
Analyze the transcript and return JSON only.

Extract these fields exactly:
- speaker_name
- tone (list of short tags)
- pacing
- sentence_style (list)
- framing_patterns (list)
- filler_usage
- audience_relationship
- humor_style
- signature_moves (list)
- dos_for_narration (list)
- donts_for_narration (list)
- evidence_quotes (list of verbatim transcript quotes)
- generated_from (object with source and notes)

Focus explicitly on:
- tone
- pacing
- sentence patterns
- audience relationship
- humor
- signature habits
- narration dos and don'ts

Transcript:
{clipped}
"""
    client = OpenAI(api_key=settings.openai_api_key)
    resp = client.responses.create(model=settings.openai_text_model, input=prompt)
    data = extract_json_object(resp.output_text)
    style = StyleProfile.model_validate(data)
    write_json(style_output_path, style.to_dict())
    return style
