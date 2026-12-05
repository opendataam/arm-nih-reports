import csv
import logging
import re
from collections import defaultdict
from itertools import islice

import duckdb

from . import config
from .extract import read_payload
from .normalize import normalize_table, topic_code
from .numbers import numeric_kind, parse_number
from .pdf_extract import FIGURE_RE, TITLE_RE, table_number
from .translations import text_id, translated, translation_map
from .utils import clean_text, read_json, sha256_file

log = logging.getLogger(__name__)


def insert(connection, table: str, records, batch_size: int = 3000) -> int:
    columns = [row[0] for row in connection.execute(f"DESCRIBE {table}").fetchall()]
    iterator = iter(records)
    total = 0
    while True:
        batch = list(islice(iterator, batch_size))
        if not batch:
            break
        values = [record.get(column) for record in batch for column in columns]
        row_placeholders = "(" + ", ".join("?" for _ in columns) + ")"
        placeholders = ", ".join(row_placeholders for _ in batch)
        connection.execute(f"INSERT INTO {table} VALUES {placeholders}", values)
        total += len(batch)
    return total


def translatable_line(text: str, is_contents: bool) -> bool:
    text = clean_text(text)
    if is_contents or not text or "....." in text:
        return False
    if not re.search(r"[\u0531-\u0587A-Za-z]", text):
        return False
    digits = sum(character.isdigit() for character in text)
    return digits <= 6 or digits / max(len(text), 1) <= 0.12


def is_contents_page(text: str) -> bool:
    return (bool(re.search(r"ԲՈՎԱՆԴԱԿՈՒԹՅՈՒՆ|CONTENTS", text, re.IGNORECASE))
            or text.count(".....") >= 3 or len(TITLE_RE.findall(text)) >= 4)


def fallback_cells(table: dict) -> list[dict]:
    records = []
    width = max((len(row) for row in table["rows"]), default=0)
    for row_index, row in enumerate(table["rows"]):
        for col_index in range(width):
            raw = clean_text(row[col_index] if col_index < len(row) else "")
            parsed = parse_number(raw)
            records.append({
                "row_index": row_index, "col_index": col_index, "text_raw": raw,
                "value_number": parsed[0] if parsed else None, "value_kind": numeric_kind(raw),
                "bbox": table["boxes"][row_index][col_index] if row_index < len(table["boxes"]) and col_index < len(table["boxes"][row_index]) else None,
                "is_header": False, "is_measure": False, "observation_mapped": False,
            })
    return records


def contains(box, x: float, y: float, padding: float = 1.5) -> bool:
    return bool(box and box[0] - padding <= x <= box[2] + padding and box[1] - padding <= y <= box[3] + padding)


def area(box) -> float:
    return max(0, box[2] - box[0]) * max(0, box[3] - box[1]) if box else float("inf")


def map_tokens(tokens: list[dict], table_records: list[dict], page_text: str, is_contents: bool) -> None:
    for token in tokens:
        x = (token["x0"] + token["x1"]) / 2
        y = (token["y0"] + token["y1"]) / 2
        candidates = [table for table in table_records if contains(table["bbox"], x, y)]
        if not candidates:
            token["mapping_status"] = "contents" if is_contents else ("figure_text" if FIGURE_RE.search(page_text) else "page_text")
            continue
        table = min(candidates, key=lambda record: area(record["bbox"]))
        token["table_id"] = table["table_id"]
        if table["object_kind"] != "table":
            token["mapping_status"] = table["object_kind"]
            continue
        cell_candidates = [cell for cell in table["cells"] if contains(cell["bbox"], x, y)]
        if not cell_candidates:
            token["mapping_status"] = "table_unassigned"
            continue
        cell = min(cell_candidates, key=lambda record: area(record["bbox"]))
        token["row_index"] = cell["row_index"]
        token["col_index"] = cell["col_index"]
        key = (cell["row_index"], cell["col_index"])
        if key in table["observation_keys"]:
            token["mapping_status"] = "observation"
        elif cell["is_header"]:
            token["mapping_status"] = "table_header"
        elif not cell["is_measure"]:
            token["mapping_status"] = "table_dimension"
        elif cell["text_raw"]:
            token["mapping_status"] = "table_text"
        else:
            token["mapping_status"] = "table_unparsed"


def load_dimensions(connection) -> None:
    insert(connection, "meta_language", [
        {"lang": "hy", "name_en": "Armenian", "name_native": "Հայերեն"},
        {"lang": "en", "name_en": "English", "name_native": "English"},
        {"lang": "ru", "name_en": "Russian", "name_native": "Русский"},
    ])
    from .normalize import REGIONS
    names = {
        "AM": ("Հայաստան", "Armenia", "Армения"), "AM-ER": ("Երևան", "Yerevan", "Ереван"),
        "AM-AG": ("Արագածոտն", "Aragatsotn", "Арагацотн"), "AM-AR": ("Արարատ", "Ararat", "Арарат"),
        "AM-AV": ("Արմավիր", "Armavir", "Армавир"), "AM-GR": ("Գեղարքունիք", "Gegharkunik", "Гегаркуник"),
        "AM-LO": ("Լոռի", "Lori", "Лори"), "AM-KT": ("Կոտայք", "Kotayk", "Котайк"),
        "AM-SH": ("Շիրակ", "Shirak", "Ширак"), "AM-SU": ("Սյունիք", "Syunik", "Сюник"),
        "AM-VD": ("Վայոց Ձոր", "Vayots Dzor", "Вайоц Дзор"), "AM-TV": ("Տավուշ", "Tavush", "Тавуш"),
    }
    insert(connection, "dim_region", [{"region_code": code, "name_hy": names[code][0], "name_en": names[code][1],
                                       "name_ru": names[code][2]} for code, _ in REGIONS])
    insert(connection, "dim_sex", [
        {"sex_code": "total", "name_hy": "Ընդամենը", "name_en": "Total", "name_ru": "Всего"},
        {"sex_code": "male", "name_hy": "Արական", "name_en": "Male", "name_ru": "Мужской"},
        {"sex_code": "female", "name_hy": "Իգական", "name_en": "Female", "name_ru": "Женский"},
    ])
    units = [
        ("percent", "Տոկոս", "Percent", "Процент"),
        ("count", "Բացարձակ թիվ", "Count", "Абсолютное число"),
        ("per_1000", "1000-ի հաշվով", "Per 1,000", "На 1 000"),
        ("per_100000", "100 000-ի հաշվով", "Per 100,000", "На 100 000"),
        ("thousand_persons", "Հազար մարդ", "Thousand persons", "Тысяча человек"),
        ("years", "Տարի", "Years", "Годы"),
        ("unspecified", "Չնշված", "Unspecified", "Не указано"),
    ]
    insert(connection, "dim_unit", [dict(zip(("unit_code", "name_hy", "name_en", "name_ru"), row)) for row in units])
    topics = [
        ("demography", "Ժողովրդագրություն", "Demography", "Демография"),
        ("mortality", "Մահացություն", "Mortality", "Смертность"),
        ("morbidity", "Հիվանդացություն", "Morbidity", "Заболеваемость"),
        ("infectious_diseases", "Վարակիչ հիվանդություններ", "Infectious diseases", "Инфекционные болезни"),
        ("malignant_neoplasms", "Չարորակ նորագոյացություններ", "Malignant neoplasms", "Злокачественные новообразования"),
        ("maternal_child_health", "Մոր և մանկան առողջություն", "Maternal and child health", "Здоровье матери и ребёнка"),
        ("health_resources_services", "Առողջապահական ռեսուրսներ և ծառայություններ", "Health resources and services", "Ресурсы и услуги здравоохранения"),
        ("general_health", "Առողջություն և առողջապահություն", "Health and healthcare", "Здоровье и здравоохранение"),
    ]
    insert(connection, "dim_topic", [dict(zip(("topic_code", "name_hy", "name_en", "name_ru"), row)) for row in topics])


def select_canonical_files(connection) -> None:
    files = connection.execute("SELECT file_id, document_id, detected_lang, duplicate_of_file_id FROM meta_file").fetchall()
    counts = dict(connection.execute("""
        SELECT t.file_id, count(*) FROM source_table t JOIN health_observation o USING (table_id)
        WHERE t.object_kind = 'table' AND t.parse_status = 'parsed' GROUP BY t.file_id
    """).fetchall())
    groups = defaultdict(list)
    for record in files:
        groups[record[1]].append(record)
    for records in groups.values():
        selected = max(records, key=lambda record: (
            counts.get(record[0], 0) > 0, record[2] == "hy", record[3] is None,
            counts.get(record[0], 0), record[0],
        ))
        connection.execute("UPDATE meta_file SET is_canonical = TRUE WHERE file_id = ?", [selected[0]])


def build() -> None:
    config.DATA_DIR.mkdir(parents=True, exist_ok=True)
    temporary = config.DATA_DIR / "arm_nih_reports.building.duckdb"
    temporary.unlink(missing_ok=True)
    connection = duckdb.connect(str(temporary))
    translations = translation_map()
    texts = {}

    def register(source_lang: str, value) -> str | None:
        source_text = clean_text(value)
        if not source_text:
            return None
        source_lang = source_lang if source_lang in {"hy", "en", "ru"} else "hy"
        identifier = text_id(source_lang, source_text)
        if identifier not in texts:
            record = {field: "" for field in ("hy", "en", "ru")}
            record[source_lang] = source_text
            texts[identifier] = {"text_id": identifier, "source_lang": source_lang, "source_text": source_text, **record}
        return identifier

    try:
        connection.execute("PRAGMA disable_progress_bar")
        connection.execute((config.SQL_DIR / "schema.sql").read_text(encoding="utf-8"))
        load_dimensions(connection)
        snapshot = read_json(config.CATALOG_DIR / "snapshot.json", {})
        insert(connection, "meta_snapshot", [{
            "fetched_at": snapshot["fetched_at"], "source_section": snapshot["source_section"],
            "expected_documents": snapshot["document_count"], "expected_files": snapshot["file_count"],
        }])
        insert(connection, "meta_page", read_json(config.CATALOG_DIR / "pages.json", []))
        documents = read_json(config.CATALOG_DIR / "documents.json", [])
        document_records = []
        for record in documents:
            title_id = register("hy", record["title_hy"])
            description_id = register("hy", record.get("description_hy"))
            document_records.append({
                **record, "title_text_id": title_id, "description_text_id": description_id,
                "title_en": record.get("title_en") or translated(translations, title_id, "en"),
                "title_ru": translated(translations, title_id, "ru"),
                "description_en": translated(translations, description_id, "en"),
                "description_ru": translated(translations, description_id, "ru"),
            })
        insert(connection, "meta_document", document_records)
        files = sorted(read_json(config.CATALOG_DIR / "files.json", []), key=lambda record: record["file_id"])
        if not files:
            raise RuntimeError("The source catalogue is empty")
        by_hash = defaultdict(list)
        for file in files:
            by_hash[file["sha256"]].append(file)
        duplicate_of = {}
        for group in by_hash.values():
            representative = min(group, key=lambda record: (record["source_lang"] != "hy", record["file_id"]))
            for file in group:
                if file["file_id"] != representative["file_id"]:
                    duplicate_of[file["file_id"]] = representative["file_id"]

        for file_index, file in enumerate(files, 1):
            path = config.ROOT / file["local_path"]
            if not path.exists() or sha256_file(path) != file["sha256"]:
                raise ValueError(f"Missing or changed source file: {file['file_id']}")
            extract_path = config.DATA_DIR / "extract" / f"{file['file_id']}.json.gz"
            if not extract_path.exists():
                raise FileNotFoundError(f"Extract {file['file_id']} first")
            payload = read_payload(extract_path)
            if payload["sha256"] != file["sha256"]:
                raise ValueError(f"Stale extraction cache for {file['file_id']}")
            detected_lang = payload["detected_lang"]
            file_source_lang = detected_lang if detected_lang in {"hy", "en"} else file["source_lang"]
            insert(connection, "meta_file", [{
                **file, "detected_lang": detected_lang, "page_count": len(payload["pages"]),
                "characters": payload["characters"], "empty_text_pages": payload["empty_text_pages"],
                "extraction_status": "completed", "duplicate_of_file_id": duplicate_of.get(file["file_id"]),
                "is_canonical": False,
            }])
            expected_entries = []
            for page in payload["pages"]:
                page_number = page["page_number"]
                page_text = page["text"]
                contents = is_contents_page(page_text)
                needs_ocr = len(page_text.strip()) < 20 and page["extraction_method"] == "embedded_text"
                insert(connection, "meta_pdf_page", [{
                    "file_id": file["file_id"], "page_number": page_number,
                    "width": page["width"], "height": page["height"], "rotation": page["rotation"],
                    "text_direction": ",".join(map(str, page.get("text_direction", [1, 0]))),
                    "extraction_method": page["extraction_method"], "detected_lang": page["detected_lang"],
                    "text": page_text, "n_lines": len(page["lines"]), "n_numeric_tokens": len(page["numeric_tokens"]),
                    "n_tables": len(page["tables"]), "needs_ocr": needs_ocr,
                }])
                lines = []
                for line in page["lines"]:
                    page_lang = page["detected_lang"] if page["detected_lang"] in {"hy", "en"} else file_source_lang
                    identifier = register(page_lang, line["text"]) if translatable_line(line["text"], contents) else None
                    lines.append({
                        "file_id": file["file_id"], "page_number": page_number, "line_index": line["line_index"],
                        "text": line["text"], "bbox": line["bbox"], "font_size": line.get("size"),
                        "confidence": line.get("confidence"), "text_id": identifier,
                    })
                insert(connection, "raw_pdf_line", lines)
                if contents:
                    for line in page["lines"]:
                        if not TITLE_RE.search(line["text"]):
                            continue
                        page_match = re.search(r"(\d+)\s*$", line["text"])
                        expected_entries.append({
                            "document_id": file["document_id"], "entry_index": len(expected_entries) + 1,
                            "table_number": table_number(line["text"]), "title_raw": line["text"],
                            "printed_page": int(page_match.group(1)) if page_match else None,
                            "source_file_id": file["file_id"], "source_page_number": page_number,
                        })
                table_records = []
                for table in page["tables"]:
                    identifier = f"{file['file_id']}:p{page_number:04d}:t{table['table_index']:02d}"
                    if table["object_kind"] == "table":
                        normalized = normalize_table(table)
                        status = normalized["status"]
                    else:
                        normalized = {"status": f"excluded_{table['object_kind']}", "cells": [], "observations": []}
                        status = normalized["status"]
                    cells = normalized["cells"] or fallback_cells(table)
                    observations = normalized["observations"]
                    observation_keys = {(observation["row_index"], observation["col_index"]) for observation in observations}
                    for cell in cells:
                        cell["observation_mapped"] = (cell["row_index"], cell["col_index"]) in observation_keys
                    title_id = register(file_source_lang, table.get("title"))
                    notes_id = register(file_source_lang, table.get("notes"))
                    numeric_cells = sum(parse_number(cell["text_raw"]) is not None for cell in cells)
                    table_record = {
                        "table_id": identifier, "file_id": file["file_id"], "document_id": file["document_id"],
                        "page_number": page_number, "table_index": table["table_index"], "family": file["family"],
                        "topic": topic_code(file["family"], table.get("title"), table.get("page_context")),
                        "object_kind": table["object_kind"],
                        "table_number": table_number(table.get("title") or "") or table.get("table_number"),
                        "title_text_id": title_id, "title_raw": table.get("title"), "notes_text_id": notes_id,
                        "notes_raw": table.get("notes"), "page_context_raw": table.get("page_context"),
                        "extraction_method": table["extraction_method"], "bbox": table["bbox"],
                        "n_rows": len(table["rows"]), "n_cols": max((len(row) for row in table["rows"]), default=0),
                        "n_numeric_cells": numeric_cells, "parse_status": status,
                        "header_end_source_row": normalized.get("header_end_source_row"),
                    }
                    table_records.append({**table_record, "cells": cells, "observation_keys": observation_keys})
                    insert(connection, "source_table", [table_record])
                    insert(connection, "raw_table_cell", [dict(cell, table_id=identifier) for cell in cells])
                    observation_records = []
                    for observation in observations:
                        row_id = register(file_source_lang, observation["row_label"])
                        column_id = register(file_source_lang, observation["column_label"])
                        observation_records.append({
                            **observation, "table_id": identifier, "row_label_text_id": row_id,
                            "column_label_text_id": column_id,
                        })
                    insert(connection, "health_observation", observation_records)
                map_tokens(page["numeric_tokens"], table_records, page_text, contents)
                insert(connection, "raw_numeric_token", [dict(token, file_id=file["file_id"], page_number=page_number)
                                                         for token in page["numeric_tokens"]])
            insert(connection, "expected_table", expected_entries)
            log.info("[%d/%d] built %s: %d pages", file_index, len(files), file["file_id"], len(payload["pages"]))

        select_canonical_files(connection)
        translation_records = []
        for identifier, required in texts.items():
            existing = translations.get(identifier, {})
            translation_records.append({
                **required, "hy": existing.get("hy") or required["hy"] or None,
                "en": existing.get("en") or required["en"] or None,
                "ru": existing.get("ru") or required["ru"] or None,
                "method": existing.get("method") or None, "reviewed": str(existing.get("reviewed", "")).casefold() in {"1", "true"},
            })
        insert(connection, "translation", translation_records)
        official_path = config.TRANSLATIONS_DIR / "official_pairs.csv"
        if official_path.exists():
            with official_path.open(encoding="utf-8", newline="") as stream:
                official_records = [{
                    "hy_text_id": text_id("hy", record["hy"]), "en_text_id": text_id("en", record["en"]),
                    "hy": record["hy"], "en": record["en"], "pair_count": int(record["pair_count"]),
                    "conflict_count": int(record["conflict_count"]),
                    "table_id_hy": record["table_id_hy"], "table_id_en": record["table_id_en"],
                } for record in csv.DictReader(stream)]
            insert(connection, "translation_official_pair", official_records)
        connection.execute((config.SQL_DIR / "views.sql").read_text(encoding="utf-8"))
        connection.execute((config.SQL_DIR / "qc.sql").read_text(encoding="utf-8"))
        errors = connection.execute("SELECT check_name, details FROM qc_summary WHERE status = 'ERROR'").fetchall()
        counts = connection.execute("SELECT count(*) FROM health_observation").fetchone()[0]
        text_count = len(texts)
        connection.close()
        if errors:
            raise RuntimeError(f"Database quality checks failed: {errors}")
        temporary.replace(config.DUCKDB_PATH)
        log.info("Built %s: %d observations, %d source texts", config.DUCKDB_PATH, counts, text_count)
    except Exception:
        connection.close()
        temporary.unlink(missing_ok=True)
        raise


def print_qc() -> None:
    if not config.DUCKDB_PATH.exists():
        raise FileNotFoundError("Build the database first")
    connection = duckdb.connect(str(config.DUCKDB_PATH), read_only=True)
    rows = connection.execute("SELECT check_name, status, details FROM qc_summary ORDER BY check_name").fetchall()
    connection.close()
    for name, status, details in rows:
        print(f"{status:5} {name:36} {details}")
    required_warnings = {"translation_completeness", "official_translation_lineage"}
    failed = [name for name, status, _ in rows if status == "ERROR" or (name in required_warnings and status == "WARN")]
    if failed:
        raise RuntimeError(f"Database has failed required quality checks: {failed}")
