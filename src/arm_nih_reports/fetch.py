import logging

from . import config
from .http import Client
from .utils import read_json, sha256_file, utc_now, write_json

log = logging.getLogger(__name__)


def fetch(client: Client | None = None) -> None:
    client = client or Client()
    path = config.CATALOG_DIR / "files.json"
    records = read_json(path, [])
    if not records:
        raise RuntimeError("The source catalogue is empty; run catalog first")
    config.FILES_DIR.mkdir(parents=True, exist_ok=True)
    for index, record in enumerate(records, 1):
        target = config.ROOT / record["local_path"]
        if target.exists() and record.get("sha256") and sha256_file(target) == record["sha256"]:
            log.info("[%d/%d] unchanged %s", index, len(records), record["file_id"])
            continue
        response = client.get(record["url"])
        if not response.content.startswith(b"%PDF-"):
            raise ValueError(f"Not a PDF: {record['url']} ({response.headers.get('Content-Type')})")
        temporary = target.with_suffix(".pdf.part")
        temporary.write_bytes(response.content)
        if sha256_file(temporary) == record.get("sha256"):
            temporary.replace(target)
            continue
        temporary.replace(target)
        record["size_bytes"] = target.stat().st_size
        record["sha256"] = sha256_file(target)
        record["downloaded_at"] = utc_now()
        write_json(path, records)
        log.info("[%d/%d] downloaded %s (%.1f MiB)", index, len(records), record["file_id"], record["size_bytes"] / 1024**2)
    missing = [record["file_id"] for record in records if not record.get("sha256")]
    if missing:
        raise RuntimeError(f"Files without checksums: {missing}")
    from .catalog import enrich_periods
    enrich_periods()
