# Lecture Narration Pipeline

This project builds a local Python pipeline for class assignments that takes:
- a transcript/captions text file
- a PDF lecture slide deck

and generates:
- `style.json` at repo root
- a timestamped project directory in `projects/`
- per-slide PNG images
- `slide_description.json`
- `premise.json`
- `arc.json`
- `slide_description_narration.json`
- one MP3 per slide
- one final narrated MP4 named after the PDF basename

## Python Version

Recommended: **Python 3.11+**

## Setup

1. Create and activate a virtual environment.
2. Install dependencies:

```bash
pip install -r requirements.txt
```

3. Copy `.env.example` to `.env` and set your API key:

```bash
cp .env.example .env
```

## ffmpeg Note

You must have `ffmpeg` and `ffprobe` installed and available on your PATH.
If needed, set `FFMPEG_BINARY` in `.env` to a full binary path.

## Transcript Input

Provide a plain text transcript file (`.txt`) with lecture speech/captions.
Long transcripts are automatically truncated to keep style extraction reliable.

## Run the Pipeline

```bash
python run_lecture_pipeline.py --pdf path/to/slides.pdf --transcript path/to/transcript.txt
```

Optional flags:
- `--project-dir <dir>`: write outputs to a specific project directory
- `--reuse`: reuse existing root `style.json` when present
- `--skip-style`: skip style generation
- `--skip-audio`: skip MP3 generation
- `--skip-video`: skip MP4 generation

## Expected Outputs

Generated in `projects/project_YYYYMMDD_HHMMSS/`:
- `premise.json`
- `arc.json`
- `slide_description.json`
- `slide_description_narration.json`
- `slide_images/slide_001.png`, ...
- `audio/slide_001.mp3`, ...
- `segments/segment_001.mp4`, ...
- `<pdf_basename>.mp4`

Also generated at repo root:
- `style.json`

## Troubleshooting

- **OpenAI auth errors**: confirm `OPENAI_API_KEY` in `.env`.
- **ffmpeg not found**: install ffmpeg/ffprobe and verify terminal access.
- **Model JSON parse errors**: rerun; structured outputs are validated with Pydantic.
- **Video step fails**: check that audio files exist and durations are valid.

## Gitignored Media

Generated media and project outputs are intentionally gitignored in `.gitignore`.
