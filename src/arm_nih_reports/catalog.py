import logging
import re
from urllib.parse import unquote, urljoin, urlparse

from lxml import html

from . import config
from .http import Client
from .utils import clean_text, read_json, sha256_bytes, utc_now, write_json

log = logging.getLogger(__name__)


def family(title: str) -> str:
    if "չարորակ" in title.casefold():
        return "malignant_neoplasms"
    if "մոր" in title.casefold() and "մանկան" in title.casefold():
        return "maternal_child_health"
    return "health_and_healthcare"


def years(text: str) -> list[int]:
    return [int(value) for value in re.findall(r"(?:19|20)\d{2}", text or "")]


def detail(tree, document_id: int, lang: str) -> dict:
    title = clean_text(" ".join(tree.xpath("//div[contains(@class, 'article-title')]//h1//text()")))
    description = clean_text(" ".join(tree.xpath("//div[contains(@class, 'article-block')]//text()")))
    if not title:
        raise ValueError(f"Title missing in publication {document_id} ({lang})")
    return {"title": title, "description": description}


def file_links(tree, document_id: int, page_url: str) -> list[dict]:
    records = []
    selectors = (
        ("hy", ("//div[contains(concat(' ', normalize-space(@class), ' '), ' article-buttons ')]"
                "[not(ancestor::div[contains(concat(' ', normalize-space(@class), ' '), ' article-block ')])]//a[@href]")),
        ("en", ("//div[contains(concat(' ', normalize-space(@class), ' '), ' article-english-version ')]//a[@href] | "
                "//div[contains(concat(' ', normalize-space(@class), ' '), ' article-block ')]"
                "//div[contains(concat(' ', normalize-space(@class), ' '), ' article-buttons ')]//a[@href]")),
    )
    for lang, xpath in selectors:
        for element in tree.xpath(xpath):
            url = urljoin(page_url, element.get("href"))
            if not urlparse(url).path.casefold().endswith(".pdf"):
                continue
            if any(record["source_lang"] == lang and record["url"] == url for record in records):
                continue
            records.append({
                "document_id": document_id,
                "source_lang": lang,
                "url": url,
                "source_page_url": page_url,
                "original_filename": unquote(urlparse(url).path.rsplit("/", 1)[-1]),
                "ext": "pdf",
                "is_official_translation": lang == "en",
            })
    if not any(record["source_lang"] == "hy" for record in records):
        raise ValueError(f"Armenian PDF missing in publication {document_id}")
    return records


def assign_file_ids(records: list[dict]) -> None:
    for lang in ("hy", "en"):
        selected = [record for record in records if record["source_lang"] == lang]
        for index, record in enumerate(selected, 1):
            suffix = f"_{lang}" if index == 1 else f"_{lang}{index}"
            record["file_id"] = f"{record['document_id']:04d}{suffix}"
            record["local_path"] = f"data/raw/files/{record['file_id']}.pdf"


def crawl(client: Client | None = None) -> dict:
    client = client or Client()
    fetched_at = utc_now()
    response = client.get(config.SECTION_URL)
    section_raw = response.content
    config.PAGES_DIR.mkdir(parents=True, exist_ok=True)
    (config.PAGES_DIR / "section_am.html").write_bytes(section_raw)
    section = html.fromstring(section_raw)
    blocks = section.xpath("//*[@id='statistical_yearbooks']")
    if len(blocks) != 1:
        raise ValueError("Expected exactly one statistical_yearbooks block")
    document_ids = []
    for href in blocks[0].xpath(".//a[contains(@href, '/statistical_yearbooks/')]/@href"):
        match = re.search(r"/statistical_yearbooks/(\d+)/am$", href)
        if match and int(match.group(1)) not in document_ids:
            document_ids.append(int(match.group(1)))
    if not document_ids:
        raise ValueError("No statistical yearbooks found")

    pages = [{
        "page_id": "section", "document_id": None, "site_lang": "am", "url": config.SECTION_URL,
        "fetched_at": fetched_at, "sha256": sha256_bytes(section_raw),
        "local_path": "data/raw/pages/section_am.html",
    }]
    documents = []
    files = []
    for document_id in document_ids:
        details = {}
        document_files = []
        for lang, site_lang in config.LANGS.items():
            url = f"{config.BASE_URL}/am/statistical_yearbooks/{document_id}/{site_lang}"
            response = client.get(url)
            raw = response.content
            path = config.PAGES_DIR / f"{document_id:04d}_{site_lang}.html"
            path.write_bytes(raw)
            tree = html.fromstring(raw)
            details[lang] = detail(tree, document_id, lang)
            for record in file_links(tree, document_id, url):
                if not any(existing["source_lang"] == record["source_lang"] and existing["url"] == record["url"]
                           for existing in document_files):
                    document_files.append(record)
            pages.append({
                "page_id": f"{document_id:04d}_{site_lang}", "document_id": document_id,
                "site_lang": site_lang, "url": url, "fetched_at": fetched_at,
                "sha256": sha256_bytes(raw), "local_path": f"data/raw/pages/{path.name}",
            })
        title_hy = details["hy"]["title"]
        description_hy = details["hy"]["description"]
        title_en = details["en"]["title"]
        if title_en == title_hy or re.search(r"[\u0531-\u0587]", title_en):
            title_en = None
        title_years = years(title_hy)
        description_years = years(description_hy)
        publication_year = max(title_years) if title_years else None
        reference_year = max(description_years) if description_years else (publication_year - 1 if publication_year else None)
        documents.append({
            "document_id": document_id, "family": family(title_hy), "title_hy": title_hy,
            "title_en": title_en, "title_ru": None, "description_hy": description_hy,
            "description_en": None, "description_ru": None,
            "publication_year": publication_year, "reference_year": reference_year, "period_source": "webpage",
            "page_hy": f"{config.BASE_URL}/am/statistical_yearbooks/{document_id}/am",
            "page_en": f"{config.BASE_URL}/am/statistical_yearbooks/{document_id}/en",
        })
        assign_file_ids(document_files)
        for record in document_files:
            files.append({**record, "family": family(title_hy)})
        log.info("Catalogued publication %d: %d PDF file(s)", document_id, len(document_files))

    old_files = {record["file_id"]: record for record in read_json(config.CATALOG_DIR / "files.json", [])}
    for record in files:
        old = old_files.get(record["file_id"], {})
        if old.get("url") == record["url"]:
            for key in ("size_bytes", "sha256", "downloaded_at"):
                if key in old:
                    record[key] = old[key]
    files.sort(key=lambda record: record["file_id"])
    write_json(config.CATALOG_DIR / "pages.json", pages)
    write_json(config.CATALOG_DIR / "documents.json", documents)
    write_json(config.CATALOG_DIR / "files.json", files)
    write_json(config.CATALOG_DIR / "snapshot.json", {
        "source_section": config.SECTION_URL, "fetched_at": fetched_at,
        "document_count": len(documents), "file_count": len(files),
    })
    log.info("Catalogued %d publications and %d PDF files", len(documents), len(files))
    return {"documents": documents, "files": files, "pages": pages}


def enrich_periods() -> None:
    import pymupdf

    path = config.CATALOG_DIR / "documents.json"
    documents = read_json(path, [])
    changed = False
    for document in documents:
        if "period_source" not in document:
            document["period_source"] = "webpage"
            changed = True
        if document.get("publication_year") is not None and document.get("reference_year") is not None:
            continue
        file_path = config.FILES_DIR / f"{document['document_id']:04d}_hy.pdf"
        if not file_path.exists():
            continue
        with pymupdf.open(file_path) as pdf:
            text = " ".join(pdf[index].get_text() for index in range(min(4, len(pdf))))
        available_years = years(text)
        if not available_years:
            continue
        publication_year = max(available_years)
        document["publication_year"] = publication_year
        if document.get("reference_year") is None:
            document["reference_year"] = publication_year - 1
        document["period_source"] = "pdf_front_matter"
        changed = True
        log.info("Publication %d periods read from PDF: publication %d, reference %d", document["document_id"],
                 document["publication_year"], document["reference_year"])
    if changed:
        write_json(path, documents)
