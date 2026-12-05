import gzip
import json
import logging
from concurrent.futures import ProcessPoolExecutor, as_completed

import pymupdf

from . import config
from .numbers import numeric_tokens
from .pdf_extract import extract_page, language
from .utils import read_json, utc_now

log = logging.getLogger(__name__)
EXTRACT_DIR = config.DATA_DIR / "extract"


def write_payload(path, payload) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with gzip.open(path, "wt", encoding="utf-8", compresslevel=6) as stream:
        json.dump(payload, stream, ensure_ascii=False, separators=(",", ":"))


def read_payload(path):
    with gzip.open(path, "rt", encoding="utf-8") as stream:
        return json.load(stream)


def ocr_page_record(record: dict) -> dict:
    return {
        "width": record["width"], "height": record["height"], "rotation": record["rotation"],
        "text": record["text"], "detected_lang": record["detected_lang"],
        "extraction_method": record["extraction_method"], "lines": record["lines"],
        "numeric_tokens": numeric_tokens(record["words"]), "tables": [],
    }


def extract_file(file: dict, force: bool = False) -> dict:
    target = EXTRACT_DIR / f"{file['file_id']}.json.gz"
    if not force and target.exists():
        try:
            cached = read_payload(target)
            if cached.get("sha256") == file.get("sha256") and cached.get("extractor_version") == 4:
                return {"file_id": file["file_id"], "pages": len(cached["pages"]), "cached": True,
                        "tables": sum(len(page["tables"]) for page in cached["pages"])}
        except (OSError, ValueError, KeyError):
            pass
    ocr_path = config.DATA_DIR / "ocr" / f"{file['file_id']}.json"
    ocr = read_json(ocr_path, {})
    if ocr.get("sha256") != file.get("sha256"):
        ocr = {}
    pages = []
    path = config.ROOT / file["local_path"]
    with pymupdf.open(path) as document:
        for index, page in enumerate(document):
            page_number = index + 1
            if len(page.get_text().strip()) < 20 and str(page_number) in ocr.get("pages", {}):
                record = ocr_page_record(ocr["pages"][str(page_number)])
            else:
                record = extract_page(page, file["family"], file["file_id"] not in config.NATIVE_TABLES_DISABLED)
            record["page_number"] = page_number
            pages.append(record)
    full_text = "\n".join(page["text"] for page in pages)
    payload = {
        "file_id": file["file_id"], "sha256": file["sha256"], "extractor_version": 4,
        "extracted_at": utc_now(), "detected_lang": language(full_text),
        "characters": len(full_text), "empty_text_pages": sum(len(page["text"].strip()) < 20 for page in pages),
        "pages": pages,
    }
    write_payload(target, payload)
    return {"file_id": file["file_id"], "pages": len(pages), "cached": False,
            "tables": sum(len(page["tables"]) for page in pages)}


def run(files: list[str], workers: int, force: bool = False) -> None:
    records = read_json(config.CATALOG_DIR / "files.json", [])
    if files:
        selected = set(files)
        records = [record for record in records if record["file_id"] in selected]
        unknown = selected - {record["file_id"] for record in records}
        if unknown:
            raise ValueError(f"Unknown file IDs: {sorted(unknown)}")
    missing = [record["file_id"] for record in records if not (config.ROOT / record["local_path"]).exists()]
    if missing:
        raise FileNotFoundError(f"Download the source files first: {missing}")
    EXTRACT_DIR.mkdir(parents=True, exist_ok=True)
    if workers <= 1:
        for index, record in enumerate(records, 1):
            result = extract_file(record, force)
            log.info("[%d/%d] extracted %s: %d pages, %d tables%s", index, len(records), result["file_id"],
                     result["pages"], result["tables"], " (cached)" if result["cached"] else "")
        return
    with ProcessPoolExecutor(max_workers=workers) as executor:
        futures = {executor.submit(extract_file, record, force): record for record in records}
        for index, future in enumerate(as_completed(futures), 1):
            result = future.result()
            log.info("[%d/%d] extracted %s: %d pages, %d tables%s", index, len(records), result["file_id"],
                     result["pages"], result["tables"], " (cached)" if result["cached"] else "")
