import csv
import logging
from collections import Counter, defaultdict

import duckdb

from . import config

log = logging.getLogger(__name__)
PAIRS_PATH = config.TRANSLATIONS_DIR / "official_pairs.csv"
FIELDS = ["hy", "en", "method", "reviewed", "pair_count", "conflict_count", "table_id_hy", "table_id_en"]


def signature(observations: list[dict]) -> tuple:
    return tuple(0.0 if observation["value"] == 0 else observation["value"] for observation in observations)


def align() -> None:
    if not config.DUCKDB_PATH.exists():
        raise FileNotFoundError("Build the database first")
    connection = duckdb.connect(str(config.DUCKDB_PATH), read_only=True)
    votes = defaultdict(Counter)
    evidence = {}
    matched_tables = 0
    try:
        documents = connection.execute("""
            SELECT document_id FROM meta_file GROUP BY document_id
            HAVING count(DISTINCT detected_lang) FILTER (WHERE detected_lang IN ('hy', 'en')) = 2
            ORDER BY document_id
        """).fetchall()
        for (document_id,) in documents:
            tables = connection.execute("""
                SELECT t.table_id, f.detected_lang, t.table_number, t.title_raw
                FROM source_table t JOIN meta_file f USING (file_id)
                WHERE t.document_id = ? AND t.object_kind = 'table' AND t.parse_status = 'parsed'
                  AND f.detected_lang IN ('hy', 'en') AND f.duplicate_of_file_id IS NULL
            """, [document_id]).fetchall()
            observations = {}
            for table_id, source_lang, number, title in tables:
                rows = connection.execute("""
                    SELECT o.value, rt.source_text, ct.source_text
                    FROM health_observation o
                    LEFT JOIN translation rt ON rt.text_id = o.row_label_text_id
                    LEFT JOIN translation ct ON ct.text_id = o.column_label_text_id
                    WHERE o.table_id = ? ORDER BY o.row_index, o.col_index
                """, [table_id]).fetchall()
                if len(rows) >= 3:
                    observations[table_id] = [{"value": row[0], "row": row[1], "column": row[2]} for row in rows]
            groups = defaultdict(lambda: defaultdict(list))
            for table_id, source_lang, number, title in tables:
                if table_id not in observations:
                    continue
                groups[signature(observations[table_id])][source_lang].append((table_id, number, title))
            for group in groups.values():
                if len(group.get("hy", [])) != 1 or len(group.get("en", [])) != 1:
                    continue
                hy_table, hy_number, hy_title = group["hy"][0]
                en_table, en_number, en_title = group["en"][0]
                if hy_number and en_number and hy_number != en_number:
                    continue
                matched_tables += 1
                pairs = [(hy_title, en_title)]
                for hy_observation, en_observation in zip(observations[hy_table], observations[en_table], strict=True):
                    pairs.append((hy_observation["row"], en_observation["row"]))
                    pairs.append((hy_observation["column"], en_observation["column"]))
                for hy, en in pairs:
                    hy = hy.strip() if hy else ""
                    en = en.strip() if en else ""
                    if not hy or not en or hy == en:
                        continue
                    votes[hy][en] += 1
                    evidence[(hy, en)] = (hy_table, en_table)
    finally:
        connection.close()
    records = []
    for hy, targets in votes.items():
        en, count = min(targets.items(), key=lambda item: (-item[1], item[0]))
        hy_table, en_table = evidence[(hy, en)]
        records.append({
            "hy": hy, "en": en, "method": "official_en", "reviewed": "false",
            "pair_count": count, "conflict_count": len(targets),
            "table_id_hy": hy_table, "table_id_en": en_table,
        })
    records.sort(key=lambda record: record["hy"])
    PAIRS_PATH.parent.mkdir(parents=True, exist_ok=True)
    with PAIRS_PATH.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=FIELDS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(records)
    log.info("Matched %d bilingual tables and wrote %d official English label pairs", matched_tables, len(records))
