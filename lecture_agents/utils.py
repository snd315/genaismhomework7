from __future__ import annotations

import base64
import json
import re
import subprocess
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


def ensure_dir(path: str | Path) -> Path:
    p = Path(path)
    p.mkdir(parents=True, exist_ok=True)
    return p


def read_text(path: str | Path, encoding: str = "utf-8") -> str:
    return Path(path).read_text(encoding=encoding)


def write_json(path: str | Path, data: Any, indent: int = 2) -> None:
    Path(path).write_text(json.dumps(data, indent=indent, ensure_ascii=False), encoding="utf-8")


def read_json(path: str | Path) -> Any:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def utc_timestamp_string() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def create_timestamped_project_dir(base_dir: str | Path = "projects") -> Path:
    base = ensure_dir(base_dir)
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    out = base / f"project_{ts}"
    ensure_dir(out)
    ensure_dir(out / "slide_images")
    ensure_dir(out / "audio")
    ensure_dir(out / "segments")
    return out


def pdf_basename(pdf_path: str | Path) -> str:
    return Path(pdf_path).stem


def sorted_slide_image_paths(slide_dir: str | Path) -> list[Path]:
    return sorted(Path(slide_dir).glob("slide_*.png"))


def run_subprocess(cmd: list[str]) -> subprocess.CompletedProcess[str]:
    return subprocess.run(cmd, check=True, capture_output=True, text=True)


def ffprobe_duration(path: str | Path, ffprobe_binary: str = "ffprobe") -> float:
    cmd = [
        ffprobe_binary,
        "-v",
        "error",
        "-show_entries",
        "format=duration",
        "-of",
        "default=noprint_wrappers=1:nokey=1",
        str(path),
    ]
    proc = run_subprocess(cmd)
    return float(proc.stdout.strip())


def estimate_speech_duration(text: str, words_per_minute: int = 145) -> float:
    words = len(text.split())
    if words == 0:
        return 0.0
    seconds = words / max(words_per_minute, 1) * 60.0
    return round(seconds, 2)


def image_to_data_url(path: str | Path) -> str:
    p = Path(path)
    data = base64.b64encode(p.read_bytes()).decode("ascii")
    return f"data:image/png;base64,{data}"


def _strip_markdown_json_fence(text: str) -> str:
    t = text.strip()
    if not t.startswith("```"):
        return t
    lines = t.splitlines()
    if lines and lines[0].startswith("```"):
        lines = lines[1:]
    if lines and lines[-1].strip().startswith("```"):
        lines = lines[:-1]
    t = "\n".join(lines).strip()
    if t.lower().startswith("json"):
        nl = t.find("\n")
        if nl != -1:
            t = t[nl + 1 :].strip()
    return t


def _json_loads_lenient(chunk: str) -> dict[str, Any]:
    try:
        return json.loads(chunk)
    except json.JSONDecodeError:
        fixed = re.sub(r",(\s*[}\]])", r"\1", chunk)
        fixed = (
            fixed.replace("\u201c", '"')
            .replace("\u201d", '"')
            .replace("\u2018", "'")
            .replace("\u2019", "'")
        )
        return json.loads(fixed)


def extract_json_object(text: str) -> dict[str, Any]:
    text = _strip_markdown_json_fence(text).strip()
    if text.startswith("{") and text.endswith("}"):
        return _json_loads_lenient(text)
    start = text.find("{")
    end = text.rfind("}")
    if start == -1 or end == -1 or end <= start:
        raise ValueError("No JSON object found in model output.")
    return _json_loads_lenient(text[start : end + 1])


def parse_model_json(raw_text: str, client: Any, repair_model: str) -> dict[str, Any]:
    try:
        return extract_json_object(raw_text)
    except (json.JSONDecodeError, ValueError):
        clipped = raw_text.strip()[:120000]
        prompt = f"""
The following model output must be exactly one valid JSON object, but it is not valid JSON.
Fix it so Python json.loads succeeds: fix bad string escapes, remove trailing commas, remove any prose outside JSON.
Return JSON only.

BROKEN OUTPUT:
{clipped}
"""
        resp = client.responses.create(model=repair_model, input=prompt)
        return extract_json_object(resp.output_text)


def model_to_dict(model_obj: Any) -> dict[str, Any]:
    if hasattr(model_obj, "model_dump"):
        return model_obj.model_dump(mode="json")
    raise TypeError("Object does not support model_dump().")
