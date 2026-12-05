import csv
import io
import logging
import subprocess
import tempfile
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

import pymupdf

from . import config
from .http import Client
from .pdf_extract import language, line_text, sanitize
from .utils import read_json, sha256_file, utc_now, write_json

log = logging.getLogger(__name__)
OCR_DIR = config.DATA_DIR / "ocr"
TESSDATA_DIR = config.DATA_DIR / "tessdata"
MODEL_URLS = {
    "hye": "https://raw.githubusercontent.com/tesseract-ocr/tessdata_fast/main/hye.traineddata",
    "eng": "https://raw.githubusercontent.com/tesseract-ocr/tessdata_fast/main/eng.traineddata",
}


def ensure_models() -> None:
    TESSDATA_DIR.mkdir(parents=True, exist_ok=True)
    client = Client()
    for lang, url in MODEL_URLS.items():
        path = TESSDATA_DIR / f"{lang}.traineddata"
        if not path.exists():
            response = client.get(url)
            path.write_bytes(response.content)
        if path.stat().st_size < 100_000:
            raise ValueError(f"OCR model is missing or too small: {path}")


def ocr_page(page, file_id: str) -> dict:
    with tempfile.TemporaryDirectory(prefix="nih-ocr-") as directory:
        image = Path(directory) / "page.png"
        pixmap = page.get_pixmap(dpi=200, colorspace=pymupdf.csGRAY)
        pixmap.save(image)
        command = [
            "tesseract", image.name, "stdout", "--tessdata-dir", str(TESSDATA_DIR.resolve()),
            "-l", "hye+eng", "--psm", "3", "-c", "tessedit_create_txt=0", "-c", "tessedit_create_tsv=1",
        ]
        try:
            result = subprocess.run(command, cwd=directory, capture_output=True, check=True, timeout=180)
        except FileNotFoundError as error:
            raise RuntimeError("Tesseract is required: https://tesseract-ocr.github.io/") from error
    payload = result.stdout.decode("utf-8", errors="replace")
    words = []
    scale_x = pixmap.width / page.rect.width
    scale_y = pixmap.height / page.rect.height
    for row in csv.DictReader(io.StringIO(payload), delimiter="\t"):
        if row.get("level") != "5" or not row.get("text", "").strip():
            continue
        words.append({
            "x0": int(row["left"]) / scale_x, "y0": int(row["top"]) / scale_y,
            "x1": (int(row["left"]) + int(row["width"])) / scale_x,
            "y1": (int(row["top"]) + int(row["height"])) / scale_y,
            "text": sanitize(row["text"]), "confidence": float(row["conf"]),
            "block": int(row["block_num"]), "paragraph": int(row["par_num"]), "line": int(row["line_num"]),
        })
    lines = []
    groups = {}
    for word in words:
        groups.setdefault((word["block"], word["paragraph"], word["line"]), []).append(word)
    for group in groups.values():
        lines.append({
            "line_index": len(lines), "text": line_text(group),
            "bbox": [min(word["x0"] for word in group), min(word["y0"] for word in group),
                     max(word["x1"] for word in group), max(word["y1"] for word in group)],
            "size": None,
            "confidence": sum(word["confidence"] for word in group) / len(group),
        })
    lines.sort(key=lambda record: (record["bbox"][1], record["bbox"][0]))
    for index, line in enumerate(lines):
        line["line_index"] = index
    text = "\n".join(line["text"] for line in lines)
    return {
        "width": page.rect.width, "height": page.rect.height, "rotation": page.rotation,
        "text": text, "detected_lang": language(text), "extraction_method": "tesseract_hye_eng",
        "lines": lines, "words": words,
    }


def ocr_file(file: dict, force: bool = False) -> dict:
    target = OCR_DIR / f"{file['file_id']}.json"
    if not force and target.exists():
        cached = read_json(target, {})
        if cached.get("sha256") == file.get("sha256"):
            return {"file_id": file["file_id"], "pages": len(cached.get("pages", {})), "cached": True}
    path = config.ROOT / file["local_path"]
    records = {}
    with pymupdf.open(path) as document:
        for index, page in enumerate(document):
            if len(page.get_text().strip()) >= 20:
                continue
            records[str(index + 1)] = ocr_page(page, file["file_id"])
    write_json(target, {
        "file_id": file["file_id"], "sha256": file["sha256"], "created_at": utc_now(),
        "engine": "tesseract", "languages": ["hye", "eng"], "dpi": 200, "psm": 3,
        "models": {lang: sha256_file(TESSDATA_DIR / f"{lang}.traineddata") for lang in MODEL_URLS},
        "pages": records,
    })
    return {"file_id": file["file_id"], "pages": len(records), "cached": False}


def run(files: list[str], workers: int, force: bool = False) -> None:
    ensure_models()
    records = read_json(config.CATALOG_DIR / "files.json", [])
    if files:
        selected = set(files)
        records = [record for record in records if record["file_id"] in selected]
        unknown = selected - {record["file_id"] for record in records}
        if unknown:
            raise ValueError(f"Unknown file IDs: {sorted(unknown)}")
    if not records:
        raise RuntimeError("No files selected")
    OCR_DIR.mkdir(parents=True, exist_ok=True)
    with ProcessPoolExecutor(max_workers=workers) as executor:
        futures = {executor.submit(ocr_file, record, force): record for record in records}
        for index, future in enumerate(as_completed(futures), 1):
            result = future.result()
            log.info("[%d/%d] OCR %s: %d page(s)%s", index, len(records), result["file_id"], result["pages"],
                     " (cached)" if result["cached"] else "")
