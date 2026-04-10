from __future__ import annotations

from pathlib import Path

from openai import OpenAI
from tqdm import tqdm

from lecture_agents.config import settings
from lecture_agents.models import SlideNarrationDocument
from lecture_agents.utils import ensure_dir, ffprobe_duration, read_json


def synthesize_slide_audio(
    narration_path: str | Path,
    project_dir: str | Path,
) -> list[dict[str, str | float]]:
    doc = SlideNarrationDocument.model_validate(read_json(narration_path))
    audio_dir = ensure_dir(Path(project_dir) / "audio")
    client = OpenAI(api_key=settings.openai_api_key)
    outputs: list[dict[str, str | float]] = []

    for slide in tqdm(doc.slides, desc="Generating TTS audio"):
        out_path = audio_dir / f"slide_{slide.slide_number:03d}.mp3"
        with client.audio.speech.with_streaming_response.create(
            model=settings.openai_tts_model,
            voice=settings.openai_tts_voice,
            input=slide.narration,
            response_format="mp3",
        ) as response:
            response.stream_to_file(str(out_path))

        duration = ffprobe_duration(out_path)
        outputs.append(
            {
                "slide_number": slide.slide_number,
                "audio_path": str(out_path),
                "duration_seconds": duration,
            }
        )
    return outputs
