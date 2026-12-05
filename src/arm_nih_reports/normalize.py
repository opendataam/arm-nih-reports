import re
from datetime import datetime

from .numbers import is_year_number, numeric_kind, parse_number
from .utils import clean_text

REGIONS = [
    ("AM", ["ՀԱՅԱՍՏԱՆ", "Հայաստանի Հանրապետություն", "Armenia", "Республика Армения", "Армения"]),
    ("AM-ER", ["Երևան", "Yerevan", "Ереван"]),
    ("AM-AG", ["Արագածոտն", "Aragatsotn", "Арагацотн"]),
    ("AM-AR", ["Արարատ", "Ararat", "Арарат"]),
    ("AM-AV", ["Արմավիր", "Armavir", "Армавир"]),
    ("AM-GR", ["Գեղարքունիք", "Gegharkunik", "Гегаркуник"]),
    ("AM-LO", ["Լոռի", "Lori", "Лори"]),
    ("AM-KT", ["Կոտայք", "Kotayk", "Котайк"]),
    ("AM-SH", ["Շիրակ", "Shirak", "Ширак"]),
    ("AM-SU", ["Սյունիք", "Syunik", "Сюник"]),
    ("AM-VD", ["Վայոց Ձոր", "Vayots Dzor", "Вайоц Дзор"]),
    ("AM-TV", ["Տավուշ", "Tavush", "Тавуш"]),
]


def region_code(*values) -> str | None:
    text = clean_text(" ".join(value or "" for value in values)).casefold()
    for code, aliases in REGIONS:
        if any(alias.casefold() in text for alias in aliases):
            return code
    return None


def sex_code(*values) -> str | None:
    text = clean_text(" ".join(value or "" for value in values)).casefold()
    if any(marker in text for marker in ("տղամարդ", "արական", "male", "мужчин", "мужской")):
        return "male"
    if any(marker in text for marker in ("կին", "իգական", "female", "женщин", "женский")):
        return "female"
    if any(marker in text for marker in ("ընդամենը", "total", "всего", "оба пола")):
        return "total"
    return None


def age_group(*values) -> str | None:
    text = clean_text(" ".join(value or "" for value in values))
    match = re.search(r"(?:\b\d{1,3}\s*[-–—]\s*\d{1,3}\b|\b\d{1,3}\s*\+)", text)
    return match.group(0) if match else None


def clean_row_label(value) -> str:
    text = clean_text(value)
    text = re.sub(r"(?<=[\u0531-\u0587A-Za-z])[-\u00ad]\s+(?=[\u0531-\u0587A-Za-z])", "", text)
    text = re.sub(r"(?:^|\s)[բհ]\.\s*ա\.?(?=\s|$)", " ", text)
    return clean_text(text)


def unit_code(title, column="", row="", notes="") -> str:
    title_text = clean_text(title).casefold()
    column_text = clean_text(column).casefold()
    row_text = clean_text(row).casefold()
    notes_text = clean_text(notes).casefold()
    text = clean_text(f"{title_text} {column_text} {row_text} {notes_text}")
    if "բ.ա" in column_text or "բացարձակ" in column_text or "absolute" in column_text:
        return "count"
    if "%" in text or "տոկոս" in text or "percent" in text or "процент" in text:
        return "percent"
    column_is_period = bool(re.fullmatch(r"(?:19|20)\d{2}|\d{1,2}[./]\d{1,2}[./](?:19|20)\d{2}", column_text))
    rate_text = title_text + " " + row_text if not column_text or column_is_period else column_text
    is_rate = any(marker in rate_text for marker in ("ցուցանիշ", "rate", "ratio", "показатель", "коэффициент"))
    if is_rate and any(marker in text for marker in ("նորածն", "նեոնատալ", "մանկական", "neonatal", "infant")):
        return "per_1000"
    if is_rate and any(marker in text for marker in ("մայրական", "maternal")):
        return "per_100000"
    if "բ.ա" in text or "բացարձակ" in text or "absolute" in text:
        return "count"
    if re.search(r"100[ ,]?000", text):
        return "per_100000"
    if re.search(r"(?:1000|1[ ,]000).*(?:հաշվով|per|на)", text) or re.search(r"(?:հաշվով|per|на).*(?:1000|1[ ,]000)", text):
        return "per_1000"
    if "հազար մարդ" in text or "thousand people" in text or "thousand population" in text or "тыс. человек" in text:
        return "thousand_persons"
    if "կյանքի սպասվող" in text or "life expectancy" in text or "продолжительность жизни" in text:
        return "years"
    if any(marker in text for marker in ("թիվ", "number", "число", "количество", "պացիենտ", "patient")):
        return "count"
    return "unspecified"


def topic_code(family: str, *values) -> str:
    if family == "malignant_neoplasms":
        return "malignant_neoplasms"
    text = clean_text(" ".join(value or "" for value in values)).casefold()
    if family == "maternal_child_health" or any(marker in text for marker in ("հղիություն", "ծննդաբեր", "մոր և մանկան", "pregnan", "maternal")):
        return "maternal_child_health"
    if any(marker in text for marker in ("չարորակ", "malignant", "neoplasm")):
        return "malignant_neoplasms"
    if any(marker in text for marker in ("մահաց", "mortality", "death")):
        return "mortality"
    if any(marker in text for marker in ("տուբերկ", "ձիահ", "միավ", "վարակ", "tuberc", "hiv", "aids", "infect")):
        return "infectious_diseases"
    if any(marker in text for marker in ("կադր", "հիվանդանոց", "բժշկական օգնություն", "human resource", "hospital", "health care", "healthcare")):
        return "health_resources_services"
    if any(marker in text for marker in ("հիվանդաց", "տարածված", "morbidity", "incidence", "prevalence")):
        return "morbidity"
    if any(marker in text for marker in ("ժողովրդագր", "բնակչ", "demograph", "population")):
        return "demography"
    return "general_health"


def period_from_text(*values) -> tuple[int | None, str | None]:
    text = clean_text(" ".join(value or "" for value in values))
    date_match = re.search(r"\b(\d{1,2})[./](\d{1,2})[./]((?:19|20)\d{2})\b", text)
    if date_match:
        day, month, year = date_match.groups()
        try:
            parsed = datetime(int(year), int(month), int(day)).date()
        except ValueError:
            pass
        else:
            return parsed.year, parsed.isoformat()
    parts = text.split("|")
    for part in reversed(parts):
        part_years = [int(value) for value in re.findall(r"(?:19|20)\d{2}", part)]
        if len(set(part_years)) == 1:
            return part_years[0], None
    return None, None


def compact_matrix(matrix: list[list], boxes: list[list]):
    matrix = [[clean_text(cell) for cell in row] for row in matrix]
    width = max((len(row) for row in matrix), default=0)
    matrix = [row + [""] * (width - len(row)) for row in matrix]
    boxes = [(row + [None] * (width - len(row))) for row in boxes]
    keep_rows = [index for index, row in enumerate(matrix) if any(row)]
    keep_cols = [index for index in range(width) if any(matrix[row][index] for row in range(len(matrix)))]
    return (
        [[matrix[r][c] for c in keep_cols] for r in keep_rows],
        [[boxes[r][c] for c in keep_cols] for r in keep_rows],
        keep_rows,
        keep_cols,
    )


def header_values(matrix: list[list[str]], header_end: int, col: int) -> str:
    parts = []
    for row_index in range(header_end):
        row = matrix[row_index]
        value = row[col]
        if not value:
            for previous in range(col - 1, -1, -1):
                if row[previous]:
                    value = row[previous]
                    break
        period_columns = [index for index, cell in enumerate(row) if re.search(r"(?:19|20)\d{2}", cell)]
        if period_columns:
            nearest = min(period_columns, key=lambda index: (abs(index - col), index > col))
            value = row[nearest]
        if value and value not in parts:
            parts.append(value)
    return clean_text(" | ".join(parts))


def normalize_table(table: dict) -> dict:
    matrix, boxes, source_rows, source_cols = compact_matrix(table["rows"], table["boxes"])
    if not matrix or not matrix[0]:
        return {"status": "empty", "cells": [], "observations": []}
    kinds = [[numeric_kind(cell) for cell in row] for row in matrix]
    values = [[(parse_number(cell) or (None, "", False))[0] for cell in row] for row in matrix]
    data_start = None
    for row_index, row in enumerate(matrix):
        nonyear = sum(value is not None and not is_year_number(value) for value in values[row_index])
        years = sum(is_year_number(value) for value in values[row_index])
        text_cells = sum(kind == "text" for kind in kinds[row_index])
        missing = sum(kind == "missing" for kind in kinds[row_index])
        if nonyear >= 2 or (nonyear >= 1 and (years >= 1 or text_cells >= 1 or len(row) <= 2)) or (missing >= 2 and text_cells >= 1):
            if nonyear == 0 and years >= 2:
                continue
            data_start = row_index
            break
    if data_start is None:
        return {"status": "no_data_rows", "cells": [], "observations": []}

    data_rows = range(data_start, len(matrix))
    year_columns = set()
    for col in range(len(matrix[0])):
        present = [(matrix[r][col], values[r][col]) for r in data_rows if matrix[r][col]]
        year_count = sum(is_year_number(value) for _, value in present)
        header = " ".join(matrix[r][col] for r in range(data_start)).casefold()
        if present and year_count / len(present) >= 0.6 and (col == 0 or any(marker in header for marker in ("տար", "year"))):
            year_columns.add(col)
    measure_columns = []
    for col in range(len(matrix[0])):
        if col in year_columns:
            continue
        if any(values[r][col] is not None and not is_year_number(values[r][col]) for r in data_rows):
            measure_columns.append(col)
    if not measure_columns:
        return {"status": "no_measure_columns", "cells": [], "observations": []}

    cells = []
    observations = []
    last_label = ""
    for r, row in enumerate(matrix):
        row_label = clean_row_label(" ".join(row[c] for c in range(len(row)) if c not in measure_columns and row[c]))
        inherited = False
        if r >= data_start:
            if row_label:
                last_label = row_label
            elif measure_columns:
                inherited = bool(last_label)
                row_label = last_label
        for c, raw in enumerate(row):
            source_row = source_rows[r]
            source_col = source_cols[c]
            kind = kinds[r][c]
            value = values[r][c]
            cells.append({
                "row_index": source_row, "col_index": source_col, "text_raw": raw,
                "value_number": value, "value_kind": kind, "bbox": boxes[r][c],
                "is_header": r < data_start, "is_measure": c in measure_columns and r >= data_start,
            })
            if r < data_start or c not in measure_columns or value is None or is_year_number(value) and c in year_columns:
                continue
            column_label = header_values(matrix, data_start, c)
            title = table.get("title", "")
            year, date = period_from_text(column_label)
            if year is None:
                year, date = period_from_text(row_label)
            if year is None:
                year, date = period_from_text(title)
            parsed = parse_number(raw)
            observations.append({
                "row_index": source_row, "col_index": source_col,
                "row_label_raw": clean_text(" ".join(row[x] for x in range(len(row)) if x not in measure_columns and row[x])),
                "row_label": row_label, "column_label": column_label, "column_label_raw": column_label,
                "row_label_inherited": inherited, "period_year": year, "period_date": date,
                "region_code": region_code(row_label, column_label, title),
                "sex_code": sex_code(row_label, column_label), "age_group": age_group(row_label, column_label),
                "unit_code": unit_code(title, column_label, row_label, table.get("notes", "")),
                "topic": topic_code(table.get("family", "health_and_healthcare"), title, table.get("page_context", "")),
                "value": value, "qualifier": parsed[1] if parsed else None,
                "is_percent": parsed[2] if parsed else False,
            })
    return {
        "status": "parsed" if observations else "no_observations", "cells": cells, "observations": observations,
        "header_end_source_row": source_rows[data_start], "source_to_compact": {"rows": source_rows, "cols": source_cols},
    }
