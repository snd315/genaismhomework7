from __future__ import annotations

import argparse
import logging
from pathlib import Path

from lecture_agents.arc_agent import build_arc
from lecture_agents.narration_agent import generate_narration
from lecture_agents.premise_agent import infer_premise
from lecture_agents.slide_description_agent import generate_slide_descriptions
from lecture_agents.slide_rasterizer import rasterize_pdf_to_images
from lecture_agents.transcript_style_agent import infer_style_from_transcript
from lecture_agents.tts_agent import synthesize_slide_audio
from lecture_agents.utils import (
    create_timestamped_project_dir,
    pdf_basename,
    sorted_slide_image_paths,
)
from lecture_agents.video_assembler import assemble_narrated_video


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Lecture narration generation pipeline.")
    parser.add_argument("--pdf", required=True, help="Path to source PDF slide deck.")
    parser.add_argument("--transcript", required=True, help="Path to transcript/captions text file.")
    parser.add_argument("--project-dir", default=None, help="Optional existing project output directory.")
    parser.add_argument("--reuse", action="store_true", help="Reuse existing style.json when present.")
    parser.add_argument("--skip-style", action="store_true", help="Skip style extraction step.")
    parser.add_argument("--skip-audio", action="store_true", help="Skip TTS audio generation.")
    parser.add_argument("--skip-video", action="store_true", help="Skip final video assembly.")
    parser.add_argument(
        "--resume",
        action="store_true",
        help="With --project-dir, skip steps whose outputs already exist (resume after partial run).",
    )
    return parser.parse_args()


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s | %(levelname)s | %(message)s")
    args = parse_args()

    pdf_path = Path(args.pdf)
    transcript_path = Path(args.transcript)
    if not pdf_path.exists():
        raise FileNotFoundError(f"PDF not found: {pdf_path}")
    if not transcript_path.exists():
        raise FileNotFoundError(f"Transcript not found: {transcript_path}")
    if args.resume and not args.project_dir:
        raise ValueError("--resume requires --project-dir")

    style_path = Path("style.json")
    if not args.skip_style:
        logging.info("Step 1/9: Creating or reusing style profile...")
        infer_style_from_transcript(transcript_path, style_output_path=style_path, reuse=args.reuse)
    else:
        logging.info("Step 1/9: Skipping style extraction.")

    if args.project_dir:
        project_dir = Path(args.project_dir)
        project_dir.mkdir(parents=True, exist_ok=True)
        (project_dir / "slide_images").mkdir(parents=True, exist_ok=True)
        (project_dir / "audio").mkdir(parents=True, exist_ok=True)
        (project_dir / "segments").mkdir(parents=True, exist_ok=True)
    else:
        logging.info("Step 2/9: Creating timestamped project directory...")
        project_dir = create_timestamped_project_dir("projects")
    logging.info("Using project directory: %s", project_dir)

    slide_dir = project_dir / "slide_images"
    if args.resume and sorted_slide_image_paths(slide_dir):
        logging.info("Step 3/9: Skipping rasterize (slide images already present).")
        slide_paths = sorted_slide_image_paths(slide_dir)
    else:
        logging.info("Step 3/9: Rasterizing PDF slides...")
        slide_paths = rasterize_pdf_to_images(pdf_path, project_dir)

    slide_description_path = project_dir / "slide_description.json"
    if args.resume and slide_description_path.exists():
        logging.info("Step 4/9: Skipping slide descriptions (slide_description.json exists).")
    else:
        logging.info("Step 4/9: Generating slide descriptions...")
        generate_slide_descriptions(pdf_path, slide_paths, slide_description_path)

    premise_path = project_dir / "premise.json"
    if args.resume and premise_path.exists():
        logging.info("Step 5/9: Skipping premise (premise.json exists).")
    else:
        logging.info("Step 5/9: Generating premise...")
        infer_premise(slide_description_path, premise_path)

    arc_path = project_dir / "arc.json"
    if args.resume and arc_path.exists():
        logging.info("Step 6/9: Skipping arc (arc.json exists).")
    else:
        logging.info("Step 6/9: Generating narrative arc...")
        build_arc(premise_path, slide_description_path, arc_path)

    narration_path = project_dir / "slide_description_narration.json"
    if args.resume and narration_path.exists():
        logging.info("Step 7/9: Skipping narrations (slide_description_narration.json exists).")
    else:
        logging.info("Step 7/9: Generating slide narrations...")
        generate_narration(pdf_path, style_path, premise_path, arc_path, slide_description_path, narration_path)

    audio_paths: list[Path] = []
    if not args.skip_audio:
        logging.info("Step 8/9: Generating slide MP3 files...")
        audio_meta = synthesize_slide_audio(narration_path, project_dir)
        audio_paths = [Path(item["audio_path"]) for item in audio_meta]
    else:
        logging.info("Step 8/9: Skipping audio generation.")
        audio_paths = sorted((project_dir / "audio").glob("slide_*.mp3"))

    output_mp4 = project_dir / f"{pdf_basename(pdf_path)}.mp4"
    if not args.skip_video:
        if args.resume and output_mp4.exists():
            logging.info("Step 9/9: Skipping video assembly (%s exists).", output_mp4.name)
        else:
            logging.info("Step 9/9: Assembling final MP4...")
            if not audio_paths:
                raise RuntimeError("No audio files found; cannot assemble video.")
            image_paths = sorted_slide_image_paths(project_dir / "slide_images")
            assemble_narrated_video(image_paths, sorted(audio_paths), project_dir, output_mp4)
            logging.info("Final video created: %s", output_mp4)
    else:
        logging.info("Step 9/9: Skipping video assembly.")

    logging.info("Pipeline complete.")


if __name__ == "__main__":
    main()
