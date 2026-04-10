from __future__ import annotations

from pathlib import Path

import fitz

from lecture_agents.utils import ensure_dir


def rasterize_pdf_to_images(pdf_path: str | Path, project_dir: str | Path, zoom: float = 2.0) -> list[Path]:
    pdf_path = Path(pdf_path)
    slide_dir = ensure_dir(Path(project_dir) / "slide_images")
    image_paths: list[Path] = []
    matrix = fitz.Matrix(zoom, zoom)
    with fitz.open(pdf_path) as doc:
        for index, page in enumerate(doc, start=1):
            pix = page.get_pixmap(matrix=matrix, alpha=False)
            out = slide_dir / f"slide_{index:03d}.png"
            pix.save(out)
            image_paths.append(out)
    return image_paths
