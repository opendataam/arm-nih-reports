import math
import re

NUMBER_PATTERN = r"[+-]?(?:\d+(?:[.,]\d+)?|\d{1,3}(?:[ \u00a0]\d{3})+(?:[.,]\d+)?)"
NUMBER_RE = re.compile(rf"^(?P<qualifier>[<>≤≥]?)(?P<number>{NUMBER_PATTERN})(?P<percent>%?)$")
YEAR_RE = re.compile(r"^(?P<year>(?:19|20)\d{2})(?:թ\.?|տ\.?)?$")
YEAR_RANGE_RE = re.compile(r"^((?:19|20)\d{2})\s*[-–—]\s*((?:19|20)\d{2})(?:թ\.?)?$")
DATE_RE = re.compile(r"^\d{1,2}[./]\d{1,2}[./](?:19|20)\d{2}$")
MISSING_RE = re.compile(r"^[-–—…]+$|^\.*$")


def parse_number(value):
    if value is None or isinstance(value, bool):
        return None
    text = str(value).strip().replace("\u2212", "-").replace("−", "-")
    text = re.sub(r"\s*\n\s*", " ", text)
    match = NUMBER_RE.fullmatch(text)
    if not match:
        return None
    number = match.group("number").replace(" ", "").replace("\u00a0", "").replace(",", ".")
    try:
        result = float(number)
    except ValueError:
        return None
    if not math.isfinite(result):
        return None
    return result, match.group("qualifier"), bool(match.group("percent"))


def numeric_kind(value) -> str:
    if value is None:
        return "empty"
    text = str(value).strip()
    if not text:
        return "empty"
    if MISSING_RE.fullmatch(text):
        return "missing"
    if DATE_RE.fullmatch(text):
        return "date"
    if YEAR_RANGE_RE.fullmatch(text):
        return "year_range"
    if YEAR_RE.fullmatch(text):
        return "year"
    parsed = parse_number(text)
    if parsed is not None:
        return "number"
    return "text"


def is_year_number(value) -> bool:
    return value is not None and float(value).is_integer() and 1900 <= value <= 2100


def merge_thousands(words: list[dict]) -> list[dict]:
    merged = []
    for word in sorted(words, key=lambda item: ((item["y0"] + item["y1"]) / 2, item["x0"])):
        if merged:
            previous = merged[-1]
            previous_center = (previous["y0"] + previous["y1"]) / 2
            current_center = (word["y0"] + word["y1"]) / 2
            gap = word["x0"] - previous["x1"]
            if (re.fullmatch(r"\d{1,3}", previous["text"]) and re.fullmatch(r"\d{3}", word["text"])
                    and abs(previous_center - current_center) <= 2 and 0 <= gap <= 5):
                previous["x1"] = word["x1"]
                previous["text"] = previous["text"] + " " + word["text"]
                continue
        merged.append(dict(word))
    return merged


def numeric_tokens(words: list[dict]) -> list[dict]:
    records = []
    for word in merge_thousands(words):
        text = word["text"].strip()
        kind = numeric_kind(text)
        if kind not in {"number", "year", "date", "year_range"}:
            continue
        parsed = parse_number(text)
        records.append({
            "token_index": len(records), "raw_text": text, "value": parsed[0] if parsed else None,
            "token_kind": kind, "qualifier": parsed[1] if parsed else None,
            "x0": word["x0"], "y0": word["y0"], "x1": word["x1"], "y1": word["y1"],
        })
    return records
