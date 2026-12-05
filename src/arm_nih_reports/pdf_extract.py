import re
import statistics
from itertools import pairwise

from .normalize import topic_code
from .numbers import merge_thousands, numeric_kind, numeric_tokens, parse_number
from .utils import clean_text

TITLE_RE = re.compile(r"\b(?:Աղյուսակ|Table)\s*\d", re.IGNORECASE)
OBJECT_RE = re.compile(r"\b(?:Աղյուսակ|Գծապատկեր|Table|Figure|Chart)\s*\d", re.IGNORECASE)
FIGURE_RE = re.compile(r"\b(?:Գծապատկեր|Figure|Chart)\s*\d", re.IGNORECASE)
HEADER_MARKERS = ("ընդամենը", "այդ թվում", "total", "male", "female", "բ.ա.", "հ.ա.")


def sanitize(value) -> str:
    return clean_text(re.sub(r"[\x00-\x1f]", " ", value or ""))


def language(text: str) -> str:
    armenian = len(re.findall(r"[\u0531-\u0587]", text))
    latin = len(re.findall(r"[A-Za-z]", text))
    if armenian > latin * 2:
        return "hy"
    if latin > armenian * 2:
        return "en"
    return "mixed"


def embedded_words(page) -> list[dict]:
    words = [{"x0": word[0], "y0": word[1], "x1": word[2], "y1": word[3], "text": sanitize(word[4])}
             for word in page.get_text("words", sort=True) if sanitize(word[4])]
    return merge_thousands(words)


def embedded_lines(page) -> list[dict]:
    records = []
    for block in page.get_text("dict", sort=True).get("blocks", []):
        if block.get("type") != 0:
            continue
        for line in block.get("lines", []):
            text = sanitize("".join(span.get("text", "") for span in line.get("spans", [])))
            if not text:
                continue
            records.append({"line_index": len(records), "text": text, "bbox": list(line["bbox"]),
                            "size": max((span.get("size", 0) for span in line.get("spans", [])), default=0),
                            "confidence": None, "direction": list(line.get("dir", (1, 0)))})
    records.sort(key=lambda record: (record["bbox"][1], record["bbox"][0]))
    for index, record in enumerate(records):
        record["line_index"] = index
    return records


def lines_from_words(words: list[dict], tolerance: float = 3.0) -> list[list[dict]]:
    groups = []
    for word in sorted(words, key=lambda item: ((item["y0"] + item["y1"]) / 2, item["x0"])):
        center = (word["y0"] + word["y1"]) / 2
        if not groups or abs(center - groups[-1][0]) > tolerance:
            groups.append([center, [word]])
        else:
            groups[-1][1].append(word)
            groups[-1][0] = statistics.mean((item["y0"] + item["y1"]) / 2 for item in groups[-1][1])
    return [sorted(group[1], key=lambda item: item["x0"]) for group in groups]


def line_text(words: list[dict]) -> str:
    if words and all("y0" in word and "y1" in word for word in words):
        groups = lines_from_words(words)
        if len(groups) > 1:
            return sanitize(" ".join(line_text(group) for group in groups))
    return sanitize(" ".join(word["text"] for word in sorted(words, key=lambda item: item["x0"])))


def table_number(title: str) -> str | None:
    match = re.search(r"(?:Աղյուսակ|Table)\s*(\d+[A-Za-z]*)", title or "", re.IGNORECASE)
    if not match:
        return None
    value = match.group(1)
    remainder = title[match.end():]
    suffix = re.match(r"\s+([A-Za-zԱ-Ֆա-ֆ]{1,2})(?=\s*\.)", remainder)
    if suffix:
        value += suffix.group(1)
        remainder = remainder[suffix.end():]
    while True:
        if value.isdigit() and re.match(r"\s*\.\s+\d", remainder):
            break
        part = re.match(r"\s*[.\-]\s*([0-9A-Za-zԱ-Ֆա-ֆ]+)", remainder)
        if not part:
            break
        token = part.group(1)
        if not re.search(r"\d", token) and not re.match(r"\s*\.\s*\d", remainder[part.end():]):
            break
        value += "." + token
        remainder = remainder[part.end():]
    return value


def object_kind(title: str, page_text: str, is_contents: bool) -> str:
    if is_contents:
        return "contents"
    if FIGURE_RE.search(title) or (not TITLE_RE.search(title) and FIGURE_RE.search(page_text)):
        return "figure"
    return "table"


def find_title(lines: list[dict], bbox, page_text: str) -> str:
    candidates = [index for index, line in enumerate(lines)
                  if OBJECT_RE.search(line["text"]) and line["bbox"][1] <= bbox[1] + 2 and bbox[1] - line["bbox"][1] < 350]
    if not candidates:
        return ""
    start = candidates[-1]
    selected = []
    for line in lines[start:]:
        if line["bbox"][1] >= bbox[1] - 1:
            break
        if OBJECT_RE.search(line["text"]) and selected:
            break
        selected.append(line["text"])
    return sanitize(" ".join(selected))


def cluster_positions(values: list[float], tolerance: float = 9.0) -> list[dict]:
    clusters = []
    for value in sorted(values):
        if not clusters or value - clusters[-1]["center"] > tolerance:
            clusters.append({"center": value, "values": [value]})
        else:
            cluster = clusters[-1]
            cluster["values"].append(value)
            cluster["center"] = statistics.mean(cluster["values"])
    return clusters


def geometry_table(title_lines: list[dict], region_words: list[dict], bbox, family: str) -> dict | None:
    if not title_lines or not region_words:
        return None
    title_end_guess = title_lines[0]["bbox"][3]
    candidates = [word for word in region_words if word["y0"] >= title_end_guess]
    grouped = lines_from_words(candidates)
    footnote_groups = [group for group in grouped if line_text(group).startswith("*") or
                       ("հ.ա" in line_text(group) and "1000" in line_text(group))]
    footnote_words = [word for group in footnote_groups for word in group]
    grouped = [group for group in grouped if group not in footnote_groups]
    anchors = []
    for group in grouped:
        numbers = [word for word in group if numeric_kind(word["text"]) == "number"]
        missing = [word for word in group if numeric_kind(word["text"]) == "missing"]
        if len(numbers) >= 2 or (len(missing) >= 2 and any(numeric_kind(word["text"]) == "text" for word in group)):
            anchors.append(group)
    if len(anchors) < 2:
        return None
    positions = [word["x0"] for group in anchors for word in group if numeric_kind(word["text"]) in {"number", "missing"}]
    clusters = [cluster for cluster in cluster_positions(positions) if len(cluster["values"]) >= max(2, len(anchors) // 5)]
    if not 2 <= len(clusters) <= 40:
        return None
    centers = [cluster["center"] for cluster in clusters]
    anchor_centers = [statistics.mean((word["y0"] + word["y1"]) / 2 for word in group) for group in anchors]
    spacings = [b - a for a, b in pairwise(anchor_centers) if b - a > 3]
    if not spacings:
        return None
    typical_spacing = statistics.median(spacings)
    first_center = anchor_centers[0]
    year_headers = []
    for group in grouped:
        center = statistics.mean((word["y0"] + word["y1"]) / 2 for word in group)
        year_count = sum(numeric_kind(word["text"]) == "year" for word in group)
        if center < first_center and year_count >= 2:
            year_headers.append((center, group))
    first_top = ((year_headers[-1][0] + first_center) / 2 if year_headers else first_center - typical_spacing / 2)
    structural_words = {"արական", "իգական", "բ.ա.", "հ.ա.", "այդ", "թվում՝", "`", "total", "male", "female"}
    structural_gap_count = 0
    for left, right in pairwise(anchor_centers):
        if any(left < statistics.mean((word["y0"] + word["y1"]) / 2 for word in group) < right and
               any(word["text"].casefold() in structural_words for word in group) for group in grouped):
            structural_gap_count += 1
    preceding_labels = structural_gap_count >= max(1, len(anchor_centers) // 2)
    first_data_x = centers[0]
    data_rows = []
    for group, center in zip(anchors, anchor_centers):
        row = [""] * (len(centers) + 1)
        boxes = [None] * len(row)
        values = [word for word in group if numeric_kind(word["text"]) in {"number", "missing", "year"}]
        for word in values:
            index = min(range(len(centers)), key=lambda item: abs(word["x0"] - centers[item]))
            if abs(word["x0"] - centers[index]) > 18:
                continue
            row[index + 1] = word["text"]
            boxes[index + 1] = [word["x0"], word["y0"], word["x1"], word["y1"]]
        if sum(bool(value) for value in row[1:]) < 2:
            continue
        data_rows.append({"center": center, "row": row, "boxes": boxes})
    if len(data_rows) < 2:
        return None
    boundaries = []
    for index, data in enumerate(data_rows):
        if index == 0:
            top = first_top
        else:
            top = (data_rows[index - 1]["center"] + data["center"]) / 2
        bottom = ((data["center"] + data_rows[index + 1]["center"]) / 2 if index + 1 < len(data_rows)
                  else data["center"] + typical_spacing / 2)
        boundaries.append((top, bottom))
    label_words = [word for word in candidates if word["x1"] < first_data_x - 4 and word not in footnote_words]
    for data, (top, bottom) in zip(data_rows, boundaries):
        selected = [word for word in label_words if top <= (word["y0"] + word["y1"]) / 2 < bottom]
        if selected:
            data["row"][0] = line_text(selected)
            data["boxes"][0] = [min(word["x0"] for word in selected), min(word["y0"] for word in selected),
                                max(word["x1"] for word in selected), max(word["y1"] for word in selected)]

    selected_title_lines = []
    for line in title_lines[:3]:
        if selected_title_lines and sum(numeric_kind(word["text"]) == "year" for word in region_words
                                       if line["bbox"][1] <= (word["y0"] + word["y1"]) / 2 < line["bbox"][3]) >= 2:
            break
        if selected_title_lines and (any(marker in line["text"].casefold() for marker in HEADER_MARKERS) or
                                     line["text"].casefold() in {"կանայք", "տղամարդիկ", "արական", "իգական"}):
            break
        selected_title_lines.append(line)
    title = line_text([{"text": line["text"], "x0": line["bbox"][0]} for line in selected_title_lines])
    title_bottom = selected_title_lines[-1]["bbox"][3]
    if preceding_labels:
        for index, data in enumerate(data_rows):
            lower = title_bottom if index == 0 else data_rows[index - 1]["center"]
            upper = data["center"] + 1
            selected = []
            for group in grouped:
                center = statistics.mean((word["y0"] + word["y1"]) / 2 for word in group)
                if not lower < center < upper or abs(center - data["center"]) <= 1:
                    continue
                selected.extend(word for word in group if word["text"].casefold() not in structural_words and
                                word["x0"] < centers[-1] + 10)
            data["row"][0] = line_text(selected) if selected else ""
            data["boxes"][0] = ([min(word["x0"] for word in selected), min(word["y0"] for word in selected),
                                 max(word["x1"] for word in selected), max(word["y1"] for word in selected)]
                                if selected else None)
    elif not year_headers and data_rows:
        header_boundaries = []
        for group in grouped:
            center = statistics.mean((word["y0"] + word["y1"]) / 2 for word in group)
            text = line_text(group).casefold()
            if title_bottom <= center < data_rows[0]["center"] and (any(marker in text for marker in HEADER_MARKERS) or
                                                                   "տարիքային խմբ" in text or "հիվանդություններ" == text):
                header_boundaries.append(center)
        first_top = max(header_boundaries) + 1 if header_boundaries else title_bottom
        boundaries[0] = (first_top, boundaries[0][1])
        for data, (top, bottom) in zip(data_rows, boundaries):
            selected = [word for word in label_words if top <= (word["y0"] + word["y1"]) / 2 < bottom]
            data["row"][0] = line_text(selected) if selected else ""
            data["boxes"][0] = ([min(word["x0"] for word in selected), min(word["y0"] for word in selected),
                                 max(word["x1"] for word in selected), max(word["y1"] for word in selected)]
                                if selected else None)
    header_groups = [group for group in grouped if group[0]["y0"] >= title_bottom - 1 and
                     statistics.mean((word["y0"] + word["y1"]) / 2 for word in group) < first_top]
    if preceding_labels:
        header_groups = [group for group in grouped if statistics.mean((word["y0"] + word["y1"]) / 2 for word in group) < data_rows[0]["center"]
                         and any(word["text"].casefold() in structural_words for word in group)]
    matrix = []
    boxes = []
    for group in header_groups:
        row = [""] * (len(centers) + 1)
        row_boxes = [None] * len(row)
        for word in group:
            if word["x1"] < first_data_x - 4:
                index = 0
            else:
                index = min(range(len(centers)), key=lambda item: abs(word["x0"] - centers[item])) + 1
            row[index] = sanitize(row[index] + " " + word["text"])
            row_boxes[index] = [word["x0"], word["y0"], word["x1"], word["y1"]]
        matrix.append(row)
        boxes.append(row_boxes)
    matrix.extend(data["row"] for data in data_rows)
    boxes.extend(data["boxes"] for data in data_rows)
    return {
        "bbox": [min(bbox[0], first_data_x - 20), first_top, bbox[2], max(data["center"] for data in data_rows) + 5],
        "rows": matrix, "boxes": boxes, "title": title, "table_number": table_number(title),
        "object_kind": "table", "extraction_method": "geometry_text", "parse_status": "detected",
        "family": family, "page_context": "", "topic": topic_code(family, title),
        "notes": sanitize(" ".join(line_text(group) for group in footnote_groups)),
    }


def rotated_content(page, lines: list[dict], words: list[dict]):
    directions = {}
    for line in lines:
        key = tuple(round(value, 1) for value in line.get("direction", (1, 0)))
        directions[key] = directions.get(key, 0) + len(line["text"])
    direction = max(directions, key=directions.get, default=(1.0, 0.0))
    width, height = page.rect.width, page.rect.height
    if direction == (1.0, 0.0):
        return lines, words, direction, width, height

    def box(bbox):
        if bbox is None:
            return None
        x0, y0, x1, y1 = bbox
        if direction == (0.0, -1.0):
            return [height - y1, x0, height - y0, x1]
        if direction == (0.0, 1.0):
            return [y0, width - x1, y1, width - x0]
        return [width - x1, height - y0, width - x0, height - y1]

    for line in lines:
        line["bbox"] = box(line["bbox"])
    for word in words:
        word["x0"], word["y0"], word["x1"], word["y1"] = box([word["x0"], word["y0"], word["x1"], word["y1"]])
    lines.sort(key=lambda record: (record["bbox"][1], record["bbox"][0]))
    for index, line in enumerate(lines):
        line["line_index"] = index
    if direction in {(0.0, -1.0), (0.0, 1.0)}:
        width, height = height, width
    return lines, words, direction, width, height


def running_context(lines: list[dict]) -> str:
    object_positions = [line["bbox"][1] for line in lines if OBJECT_RE.search(line["text"])]
    if not object_positions:
        return ""
    boundary = min(object_positions)
    candidates = []
    for line in lines:
        text = line["text"]
        if line["bbox"][1] >= boundary or OBJECT_RE.search(text) or "www.nih" in text:
            continue
        if re.search(r"[\u0531-\u0587]", text) or len(re.findall(r"[A-Za-z]", text)) >= 3:
            candidates.append(text)
    return sanitize(" ".join(candidates[-3:]))


def extract_page(page, family: str, use_native_tables: bool = True) -> dict:
    text = page.get_text()
    lines = embedded_lines(page)
    words = embedded_words(page)
    lines, words, direction, width, height = rotated_content(page, lines, words)
    context = running_context(lines)
    tokens = numeric_tokens(words)
    page_text = sanitize(text)
    is_contents = (bool(re.search(r"ԲՈՎԱՆԴԱԿՈՒԹՅՈՒՆ|CONTENTS", page_text, re.IGNORECASE))
                   or page_text.count(".....") >= 3 or len(TITLE_RE.findall(page_text)) >= 4)
    tables = []
    detected_tables = page.find_tables().tables if use_native_tables and direction == (1.0, 0.0) and not is_contents else []
    for tab in detected_tables:
        matrix = tab.extract()
        if len(matrix) < 2 or max((len(row) for row in matrix), default=0) < 2:
            continue
        numeric = sum(parse_number(cell) is not None for row in matrix for cell in row)
        nonyear = sum(parse_number(cell) is not None and numeric_kind(cell) == "number" for row in matrix for cell in row)
        if numeric < 2 or nonyear < 1:
            continue
        boxes = [list(row.cells) for row in tab.rows]
        title = find_title(lines, tab.bbox, page_text)
        kind = object_kind(title, page_text, is_contents)
        tables.append({
            "bbox": list(tab.bbox), "rows": matrix, "boxes": boxes, "title": title,
            "table_number": table_number(title), "object_kind": kind,
            "extraction_method": "pymupdf_lines", "parse_status": "detected", "family": family,
            "page_context": context, "topic": topic_code(family, title, context), "notes": "",
        })
    if not is_contents and words:
        object_lines = [line for line in lines if OBJECT_RE.search(line["text"])]
        for index, title_line in enumerate(object_lines):
            if not TITLE_RE.search(title_line["text"]):
                continue
            y0 = title_line["bbox"][1]
            y1 = (object_lines[index + 1]["bbox"][1] if index + 1 < len(object_lines) else height - 30)
            if y1 <= y0:
                continue
            region_tokens = [token for token in tokens if y0 <= (token["y0"] + token["y1"]) / 2 < y1
                             and token["token_kind"] == "number"]
            covered = sum(any(table["bbox"][0] - 2 <= (token["x0"] + token["x1"]) / 2 <= table["bbox"][2] + 2
                              and table["bbox"][1] - 2 <= (token["y0"] + token["y1"]) / 2 <= table["bbox"][3] + 2
                              for table in tables if table["object_kind"] == "table") for token in region_tokens)
            if region_tokens and covered / len(region_tokens) >= 0.8:
                continue
            title_lines = [line for line in lines if y0 <= line["bbox"][1] < y1]
            region_words = [word for word in words if y0 <= (word["y0"] + word["y1"]) / 2 < y1]
            table = geometry_table(title_lines, region_words, [0, y0, width, y1], family)
            if table:
                table["page_context"] = context
                table["topic"] = topic_code(family, table["title"], context)
                tables.append(table)
    tables.sort(key=lambda table: (table["bbox"][1], table["bbox"][0]))
    for index, table in enumerate(tables, 1):
        table["table_index"] = index
    return {
        "width": width, "height": height, "rotation": page.rotation, "text_direction": list(direction),
        "text": text, "detected_lang": language(text), "extraction_method": "embedded_text",
        "lines": lines, "numeric_tokens": tokens, "tables": tables,
    }
