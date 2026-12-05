import csv
import html
import json
import logging
import re
import time

import duckdb
import requests

from . import config
from .http import Client
from .utils import clean_text, stable_id

log = logging.getLogger(__name__)
LABELS_PATH = config.TRANSLATIONS_DIR / "labels.csv"
OVERRIDES_PATH = config.TRANSLATIONS_DIR / "overrides.csv"
OFFICIAL_PATH = config.TRANSLATIONS_DIR / "official_pairs.csv"
FIELDS = ("text_id", "source_lang", "source_text", "hy", "en", "ru", "method", "reviewed")
ENDPOINT = "https://translate.googleapis.com/translate_a/single"
GOOGLE_CLOUD_ENDPOINT = "https://translation.googleapis.com/language/translate/v2"
OPENAI_ENDPOINT = "https://api.openai.com/v1/chat/completions"
OPENAI_MODEL = "gpt-4.1-mini"
LANGUAGE_NAMES = {"hy": "Armenian", "en": "English", "ru": "Russian"}


def text_id(source_lang: str, source_text: str) -> str:
    return stable_id("text", f"{source_lang}\0{clean_text(source_text)}")


def read_csv(path) -> dict[tuple[str, str], dict]:
    if not path.exists():
        return {}
    with path.open(encoding="utf-8", newline="") as stream:
        return {(record["source_lang"], record["source_text"]): record for record in csv.DictReader(stream)
                if record.get("source_text") and record.get("source_lang")}


def apply_official(records: dict[tuple[str, str], dict]) -> None:
    if not OFFICIAL_PATH.exists():
        return
    with OFFICIAL_PATH.open(encoding="utf-8", newline="") as stream:
        pairs = list(csv.DictReader(stream))
    for pair in pairs:
        key = ("hy", pair["hy"])
        record = records.get(key, {field: "" for field in FIELDS})
        if record.get("method") == "manual_override":
            continue
        record.update({"text_id": text_id("hy", pair["hy"]), "source_lang": "hy", "source_text": pair["hy"], "hy": pair["hy"]})
        record["en"] = pair["en"]
        methods = {part for part in record.get("method", "").split("+")
                   if part and (not part.endswith("_en") or part == "official_en")}
        methods.add("official_en")
        record["method"] = "+".join(sorted(methods))
        record["reviewed"] = "false"
        records[key] = record
        reverse_key = ("en", pair["en"])
        reverse = records.get(reverse_key, {field: "" for field in FIELDS})
        if reverse.get("method") != "manual_override":
            reverse.update({"text_id": text_id("en", pair["en"]), "source_lang": "en", "source_text": pair["en"], "en": pair["en"]})
            reverse["hy"] = pair["hy"]
            reverse_methods = {part for part in reverse.get("method", "").split("+")
                               if part and (not part.endswith("_hy") or part == "official_hy")}
            reverse_methods.add("official_hy")
            reverse["method"] = "+".join(sorted(reverse_methods))
            reverse["reviewed"] = "false"
            records[reverse_key] = reverse


def translation_map() -> dict[str, dict]:
    records = read_csv(LABELS_PATH)
    apply_official(records)
    for key, override in read_csv(OVERRIDES_PATH).items():
        source_lang, source_text = key
        record = {field: override.get(field, "") for field in FIELDS}
        record.update({
            "text_id": text_id(source_lang, source_text), "source_lang": source_lang, "source_text": source_text,
            "method": "manual_override", "reviewed": "true",
        })
        record[source_lang] = source_text
        records[key] = record
    return {record["text_id"]: record for record in records.values()}


def translated(records: dict[str, dict], identifier: str | None, lang: str):
    if not identifier or identifier not in records:
        return None
    return records[identifier].get(lang) or None


def write_labels(records: dict[tuple[str, str], dict]) -> None:
    LABELS_PATH.parent.mkdir(parents=True, exist_ok=True)
    with LABELS_PATH.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=FIELDS, lineterminator="\n")
        writer.writeheader()
        for key in sorted(records):
            writer.writerow({field: records[key].get(field, "") for field in FIELDS})


def decode_response(payload, preserve_lines: bool = False) -> str:
    value = html.unescape("".join(segment[0] for segment in payload[0] if segment and segment[0]))
    return value if preserve_lines else clean_text(value)


def request_translation(client: Client, source_text: str, source_lang: str, target_lang: str, preserve_lines=False):
    for attempt in range(4):
        try:
            response = client.get(ENDPOINT, params={
                "client": "gtx", "sl": source_lang, "tl": target_lang, "dt": "t", "q": source_text,
            })
            return decode_response(response.json(), preserve_lines)
        except RuntimeError as error:
            response = getattr(error.__cause__, "response", None)
            if response is None or response.status_code != 429 or attempt == 3:
                raise
            wait = 60 * (attempt + 1)
            log.warning("Translation rate limit (HTTP 429); waiting %d seconds", wait)
            time.sleep(wait)
    raise RuntimeError("Translation request failed")


def translate_single(client: Client, source_text: str, source_lang: str, target_lang: str) -> str:
    if len(source_text) <= 900:
        return request_translation(client, source_text, source_lang, target_lang)
    sentences = re.split(r"(?<=[.!?։])\s+", source_text)
    chunks = []
    current = ""
    for sentence in sentences:
        words = sentence.split()
        for word in words:
            if len(current) + len(word) + 1 > 900 and current:
                chunks.append(current)
                current = ""
            current = clean_text(current + " " + word)
        if len(current) > 700:
            chunks.append(current)
            current = ""
    if current:
        chunks.append(current)
    return clean_text(" ".join(request_translation(client, chunk, source_lang, target_lang) for chunk in chunks))


def translate_group(client: Client, texts: list[str], source_lang: str, target_lang: str) -> list[str]:
    if len(texts) == 1:
        return [translate_single(client, texts[0], source_lang, target_lang)]
    combined = "\n".join(texts)
    translated_text = request_translation(client, combined, source_lang, target_lang, preserve_lines=True)
    lines = [clean_text(line) for line in translated_text.replace("\r", "").split("\n")]
    if lines and not lines[-1]:
        lines.pop()
    if len(lines) == len(texts) and all(lines):
        return lines
    log.warning("Translation batch changed line boundaries; retrying %d texts individually", len(texts))
    return [request_translation(client, text, source_lang, target_lang) for text in texts]


def translate_google_cloud_group(texts: list[str], source_lang: str, target_lang: str) -> list[str]:
    import os

    api_key = os.environ.get("GOOGLE_API_KEY")
    access_token = os.environ.get("GOOGLE_ACCESS_TOKEN")
    if not access_token:
        try:
            from google.auth import default
            from google.auth.exceptions import DefaultCredentialsError, RefreshError
            from google.auth.transport.requests import Request
            credentials, _ = default(scopes=["https://www.googleapis.com/auth/cloud-translation"])
            if not credentials.valid:
                credentials.refresh(Request())
            access_token = credentials.token
        except (DefaultCredentialsError, RefreshError):
            pass
    if access_token:
        headers = {"Authorization": f"Bearer {access_token}"}
    elif api_key:
        headers = {"X-Goog-Api-Key": api_key}
    else:
        raise RuntimeError("Google Cloud requires OAuth credentials or GOOGLE_ACCESS_TOKEN")
    data = [("source", source_lang), ("target", target_lang), ("format", "text")]
    data.extend(("q", text) for text in texts)
    for attempt in range(4):
        response = requests.post(GOOGLE_CLOUD_ENDPOINT, headers=headers, data=data, timeout=120)
        if response.status_code == 429 or response.status_code >= 500:
            if attempt == 3:
                raise RuntimeError(f"Google Cloud Translation returned HTTP {response.status_code}")
            time.sleep(5 * (attempt + 1))
            continue
        if response.status_code >= 400:
            error = response.json().get("error", {})
            raise RuntimeError(f"Google Cloud Translation returned HTTP {response.status_code}: {error.get('status', 'unknown')}")
        values = response.json().get("data", {}).get("translations", [])
        if len(values) == len(texts) and all(value.get("translatedText") for value in values):
            return [clean_text(html.unescape(value["translatedText"])) for value in values]
        raise ValueError("Google Cloud Translation returned an incomplete batch")
    raise RuntimeError("Google Cloud Translation failed")


def translate_openai_group(texts: list[str], source_lang: str, target_lang: str) -> list[str]:
    import os

    api_key = os.environ.get("OPENAI_API_KEY")
    if not api_key:
        raise RuntimeError("OPENAI_API_KEY is required for the OpenAI translation provider")
    prompt = (
        f"Translate every string in the input JSON array from {LANGUAGE_NAMES[source_lang]} to {LANGUAGE_NAMES[target_lang]}. "
        "These are Armenian public-health statistical yearbook titles, indicators, table headers and notes. "
        "Use standard medical and demographic terminology: չարորակ նորագոյացություններ means malignant neoplasms, and մարզ means marz. "
        "Preserve numbers, years, units, ICD-10 codes, meaningful abbreviations and footnote markers. "
        "Return translations in the same order, with exactly the same number of items. Never merge, split or explain items.\n"
        + json.dumps(texts, ensure_ascii=False)
    )
    payload = {
        "model": OPENAI_MODEL,
        "messages": [
            {"role": "system", "content": "You are a precise professional translator of health statistics."},
            {"role": "user", "content": prompt},
        ],
        "temperature": 0,
        "max_completion_tokens": 8192,
        "response_format": {
            "type": "json_schema",
            "json_schema": {
                "name": "health_statistical_translations", "strict": True,
                "schema": {
                    "type": "object",
                    "properties": {"translations": {"type": "array", "items": {"type": "string"},
                                                    "minItems": len(texts), "maxItems": len(texts)}},
                    "required": ["translations"], "additionalProperties": False,
                },
            },
        },
    }
    headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}
    last_error = None
    for attempt in range(4):
        try:
            response = requests.post(OPENAI_ENDPOINT, headers=headers, json=payload, timeout=300)
            if response.status_code == 429:
                error = response.json().get("error", {})
                if error.get("code") in {"insufficient_quota", "credit_balance_exhausted"}:
                    raise RuntimeError(f"OpenAI quota is exhausted: {error.get('code')}")
            if response.status_code == 429 or response.status_code >= 500:
                if attempt == 3:
                    raise RuntimeError(f"OpenAI translation returned HTTP {response.status_code}")
                time.sleep(5 * (attempt + 1))
                continue
            if response.status_code >= 400:
                raise RuntimeError(f"OpenAI translation returned HTTP {response.status_code}")
            content = response.json()["choices"][0]["message"]["content"]
            values = json.loads(content)["translations"]
            if isinstance(values, list) and len(values) == len(texts) and all(isinstance(value, str) and clean_text(value) for value in values):
                return [clean_text(value) for value in values]
            raise ValueError("OpenAI returned a different item count or an empty translation")
        except (requests.RequestException, ValueError, KeyError, json.JSONDecodeError) as error:
            last_error = error
            if attempt < 3:
                time.sleep(2 * (attempt + 1))
    if len(texts) > 1:
        results = []
        for text in texts:
            results.extend(translate_openai_group([text], source_lang, target_lang))
        return results
    raise RuntimeError(f"OpenAI {source_lang}->{target_lang} translation failed") from last_error


def required_texts() -> list[dict]:
    if not config.DUCKDB_PATH.exists():
        raise FileNotFoundError("Build the database first")
    connection = duckdb.connect(str(config.DUCKDB_PATH), read_only=True)
    try:
        rows = connection.execute("SELECT text_id, source_lang, source_text FROM v_required_translation ORDER BY source_lang, source_text").fetchall()
    finally:
        connection.close()
    return [{"text_id": row[0], "source_lang": row[1], "source_text": row[2]} for row in rows]


def translate(offline: bool = False, provider: str = "google") -> None:
    required = required_texts()
    records = read_csv(LABELS_PATH)
    apply_official(records)
    overrides = read_csv(OVERRIDES_PATH)
    pending = []
    for required_record in required:
        key = (required_record["source_lang"], required_record["source_text"])
        record = records.get(key, {field: "" for field in FIELDS})
        record.update(required_record)
        record[record["source_lang"]] = record["source_text"]
        if key in overrides:
            override = overrides[key]
            for lang in ("hy", "en", "ru"):
                if override.get(lang):
                    record[lang] = override[lang]
            record["method"] = "manual_override"
            record["reviewed"] = "true"
        records[key] = record
        if key in overrides:
            continue
        for target_lang in ("hy", "en", "ru"):
            if target_lang != record["source_lang"] and not record.get(target_lang):
                pending.append((record["source_lang"], target_lang, record["source_text"]))
    log.info("Translation memory: %d texts, %d missing translations", len(records), len(pending))
    if offline:
        write_labels(records)
        return
    if provider not in {"google", "googlecloud", "openai"}:
        raise ValueError(f"Unknown translation provider: {provider}")
    client = Client(delay=0.25)
    method_prefix = {"google": "google", "googlecloud": "googlecloud", "openai": "openai_gpt_4_1_mini"}[provider]
    completed = 0
    try:
        for source_lang, target_lang in sorted({(source, target) for source, target, _ in pending}):
            texts = [text for source, target, text in pending if source == source_lang and target == target_lang]
            batches = []
            batch = []
            length = 0
            max_texts, max_length = (40, 3000) if provider == "openai" else (50, 3500)
            for text in texts:
                if len(text) > 300:
                    if batch:
                        batches.append(batch)
                        batch = []
                        length = 0
                    batches.append([text])
                    continue
                if batch and (len(batch) >= max_texts or length + len(text) > max_length):
                    batches.append(batch)
                    batch = []
                    length = 0
                batch.append(text)
                length += len(text) + 1
            if batch:
                batches.append(batch)
            for batch in batches:
                if provider == "google":
                    results = translate_group(client, batch, source_lang, target_lang)
                elif provider == "googlecloud":
                    results = translate_google_cloud_group(batch, source_lang, target_lang)
                else:
                    results = translate_openai_group(batch, source_lang, target_lang)
                for source_text, result in zip(batch, results, strict=True):
                    if not result:
                        raise ValueError(f"Empty {target_lang} translation for {source_text!r}")
                    record = records[(source_lang, source_text)]
                    record[target_lang] = result
                    methods = {part for part in record.get("method", "").split("+") if part and part != "manual_override"}
                    methods.add(f"{method_prefix}_{target_lang}")
                    record["method"] = "+".join(sorted(methods))
                    if record.get("reviewed") != "true":
                        record["reviewed"] = "false"
                completed += len(batch)
                if completed % 100 < len(batch) or completed == len(pending):
                    write_labels(records)
                    log.info("Translated %d/%d missing strings", completed, len(pending))
    finally:
        write_labels(records)
