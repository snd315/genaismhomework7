from __future__ import annotations

from pathlib import Path

from lecture_agents.config import settings
from lecture_agents.utils import ensure_dir, run_subprocess


def make_slide_segment(
    image_path: str | Path,
    audio_path: str | Path,
    segment_path: str | Path,
    ffmpeg_binary: str | None = None,
) -> Path:
    ffmpeg = ffmpeg_binary or settings.ffmpeg_binary
    cmd = [
        ffmpeg,
        "-y",
        "-loop",
        "1",
        "-i",
        str(image_path),
        "-i",
        str(audio_path),
        "-c:v",
        "libx264",
        "-tune",
        "stillimage",
        "-c:a",
        "aac",
        "-b:a",
        "192k",
        "-pix_fmt",
        "yuv420p",
        "-shortest",
        str(segment_path),
    ]
    run_subprocess(cmd)
    return Path(segment_path)


def concatenate_segments(
    segment_paths: list[Path],
    output_path: str | Path,
    working_dir: str | Path,
    ffmpeg_binary: str | None = None,
) -> Path:
    ffmpeg = ffmpeg_binary or settings.ffmpeg_binary
    working = ensure_dir(working_dir)
    concat_file = working / "segments.txt"
    # ffmpeg resolves paths in the concat list relative to the list file's directory;
    # use absolute POSIX paths so listing works from any CWD.
    lines = [f"file '{p.resolve().as_posix()}'" for p in segment_paths]
    concat_file.write_text("\n".join(lines), encoding="utf-8")
    cmd = [
        ffmpeg,
        "-y",
        "-f",
        "concat",
        "-safe",
        "0",
        "-i",
        str(concat_file),
        "-c",
        "copy",
        str(output_path),
    ]
    run_subprocess(cmd)
    return Path(output_path)


def assemble_narrated_video(
    slide_image_paths: list[Path],
    audio_paths: list[Path],
    project_dir: str | Path,
    final_output_path: str | Path,
) -> Path:
    if len(slide_image_paths) != len(audio_paths):
        raise ValueError("Slide image count does not match audio count.")

    project_dir = Path(project_dir)
    segments_dir = ensure_dir(project_dir / "segments")
    segment_paths: list[Path] = []
    for i, (img, aud) in enumerate(zip(slide_image_paths, audio_paths), start=1):
        seg = segments_dir / f"segment_{i:03d}.mp4"
        segment_paths.append(make_slide_segment(img, aud, seg))
    return concatenate_segments(segment_paths, final_output_path, segments_dir)
