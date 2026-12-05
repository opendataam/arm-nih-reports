import logging

import duckdb

from . import config

log = logging.getLogger(__name__)
PREFIXES = [("meta_", "Metadata and provenance"), ("source_", "Detected source structures"),
            ("raw_", "Lossless extracted content"), ("health_", "Normalized observations"),
            ("expected_", "Expected contents entries"), ("dim_", "Dimensions"),
            ("translation", "Translations"), ("qc_", "Data quality"), ("v_", "Views")]
TEXT = {
    "en": {
        "generated": "Generated from the built DuckDB database by `make docs`; do not edit manually.",
        "inventory": "Source files", "documents": "Publications", "sources": "Sources", "quality": "Data quality", "yes": "yes",
        "headers": ["file", "publication", "declared/detected", "canonical", "pages", "tables", "values", "MiB", "title"],
        "document_headers": ["document", "publication", "reference", "family", "canonical file", "values", "title"],
        "family": {"health_and_healthcare": "Health and healthcare", "maternal_child_health": "Maternal and child health",
                   "malignant_neoplasms": "Malignant neoplasms"},
        "sources_summary": "This snapshot contains **{documents} publications**, **{files} PDF files** ({size:.1f} MiB) and **{pages} pages**. The canonical analytical view contains **{observations:,} numeric observations**. All URLs, local paths and SHA-256 checksums are stored in `v_sources`.",
        "source_notes": ["Only links inside the statistical-yearbooks publication cards are in scope; other NIH reports and forms are excluded.",
                         "`source_lang` describes the website link. `detected_lang` describes the extracted text. These differ for some links labelled as English.",
                         "Byte-identical files are retained as separate source records and connected by `duplicate_of_file_id`; the analytical canonical view avoids double counting.",
                         "Armenian scanned editions of the 2017 and 2018 yearbooks were processed with local Tesseract OCR. Their English text editions may supply the canonical observations."],
        "quality_intro": "Checks are regenerated during every build. `ERROR` prevents replacement of the published working database; `WARN` marks incomplete semantics or a source characteristic requiring attention.",
        "quality_headers": ["check", "status", "details"],
        "quality_notes": ["Values are never silently corrected, scaled or converted between units.",
                          "A number outside a safely parsed table is still preserved in `raw_numeric_token` with page coordinates and a mapping status.",
                          "Machine translations have `translation.reviewed = FALSE`; manual terminology overrides are explicitly marked.",
                          "Use `v_health_canonical` to avoid duplicated language editions. Use `v_health_observation` to inspect every edition."],
    },
    "ru": {
        "generated": "Создано из итоговой базы DuckDB командой `make docs`; не редактировать вручную.",
        "inventory": "Файлы источников", "documents": "Публикации", "sources": "Источники", "quality": "Качество данных", "yes": "да",
        "headers": ["файл", "публикация", "заявлен/определён", "основной", "страниц", "таблиц", "значений", "МиБ", "название"],
        "document_headers": ["документ", "публикация", "отчётный год", "раздел", "основной файл", "значений", "название"],
        "family": {"health_and_healthcare": "Здоровье и здравоохранение", "maternal_child_health": "Здоровье матери и ребёнка",
                   "malignant_neoplasms": "Злокачественные новообразования"},
        "sources_summary": "Снимок содержит **{documents} публикаций**, **{files} PDF-файлов** ({size:.1f} МиБ) и **{pages} страниц**. Основное аналитическое представление содержит **{observations:,} числовых наблюдений**. URL, локальные пути и SHA-256 сохранены в `v_sources`.",
        "source_notes": ["В охват входят только ссылки из карточек раздела статистических ежегодников; другие отчёты и формы NIH исключены.",
                         "`source_lang` обозначает язык ссылки на сайте, а `detected_lang` — язык извлечённого текста. Для части ссылок «English» они различаются.",
                         "Побайтово одинаковые файлы сохранены как отдельные источники и связаны через `duplicate_of_file_id`; основное представление исключает двойной счёт.",
                         "Армянские сканы ежегодников 2017 и 2018 годов обработаны локальным Tesseract OCR. Основные наблюдения могут быть взяты из их английских текстовых редакций."],
        "quality_intro": "Проверки выполняются при каждой сборке. `ERROR` запрещает замену рабочей базы; `WARN` отмечает неполную семантику или особенность источника.",
        "quality_headers": ["проверка", "статус", "результат"],
        "quality_notes": ["Значения не исправляются автоматически, не масштабируются и не переводятся в другие единицы.",
                          "Число вне однозначно разобранной таблицы сохраняется в `raw_numeric_token` с координатами страницы и статусом сопоставления.",
                          "Машинные переводы имеют `translation.reviewed = FALSE`; ручные терминологические замены помечены отдельно.",
                          "Используйте `v_health_canonical`, чтобы исключить дубли языковых редакций, и `v_health_observation` для анализа всех редакций."],
    },
    "hy": {
        "generated": "Ստեղծված է DuckDB բազայից `make docs` հրամանով․ ձեռքով մի խմբագրեք։",
        "inventory": "Աղբյուրի ֆայլեր", "documents": "Հրապարակումներ", "sources": "Աղբյուրներ", "quality": "Տվյալների որակ", "yes": "այո",
        "headers": ["ֆայլ", "հրապարակում", "նշված/հայտնաբերված", "հիմնական", "էջեր", "աղյուսակներ", "արժեքներ", "ՄԲ", "անվանում"],
        "document_headers": ["փաստաթուղթ", "հրապարակում", "հաշվետու տարի", "բաժին", "հիմնական ֆայլ", "արժեքներ", "անվանում"],
        "family": {"health_and_healthcare": "Առողջություն և առողջապահություն", "maternal_child_health": "Մոր և մանկան առողջություն",
                   "malignant_neoplasms": "Չարորակ նորագոյացություններ"},
        "sources_summary": "Այս հավաքածուն ներառում է **{documents} հրապարակում**, **{files} PDF ֆայլ** ({size:.1f} ՄԲ) և **{pages} էջ**։ Հիմնական վերլուծական տեսքը պարունակում է **{observations:,} թվային դիտարկում**։ URL-ները, տեղային ուղիները և SHA-256 գումարները պահվում են `v_sources`-ում։",
        "source_notes": ["Ներառված են միայն վիճակագրական տարեգրքերի հրապարակման քարտերի հղումները. NIH-ի այլ հաշվետվություններն ու ձևերը բացառված են։",
                         "`source_lang`-ը կայքի հղման լեզուն է, իսկ `detected_lang`-ը՝ հանված տեքստի լեզուն։ Որոշ «English» հղումների դեպքում դրանք տարբեր են։",
                         "Նույն բայթային ֆայլերը պահվում են որպես առանձին աղբյուրներ և կապվում են `duplicate_of_file_id` դաշտով. հիմնական տեսքը բացառում է կրկնակի հաշվարկը։",
                         "2017 և 2018 թվականների հայերեն սկանավորված տարեգրքերը մշակված են տեղային Tesseract OCR-ով։ Հիմնական դիտարկումները կարող են վերցվել անգլերեն տեքստային տարբերակներից։"],
        "quality_intro": "Ստուգումները կատարվում են յուրաքանչյուր կառուցման ժամանակ։ `ERROR`-ը արգելում է աշխատանքային բազայի փոխարինումը, իսկ `WARN`-ը նշում է ոչ ամբողջական իմաստ կամ աղբյուրի առանձնահատկություն։",
        "quality_headers": ["ստուգում", "կարգավիճակ", "արդյունք"],
        "quality_notes": ["Արժեքները ինքնաշխատ չեն ուղղվում, մասշտավորվում կամ փոխակերպվում այլ միավորների։",
                          "Ապահով ճանաչված աղյուսակից դուրս գտնվող թիվը պահվում է `raw_numeric_token`-ում՝ էջի կոորդինատներով և համապատասխանեցման կարգավիճակով։",
                          "Մեքենական թարգմանությունները ունեն `translation.reviewed = FALSE`, իսկ ձեռքի տերմինաբանական փոփոխությունները նշված են առանձին։",
                          "Օգտագործեք `v_health_canonical` լեզվային կրկնօրինակները բացառելու համար և `v_health_observation`՝ բոլոր տարբերակները ուսումնասիրելու համար։"],
    },
}


def md(value) -> str:
    return "" if value is None else str(value).replace("|", "\\|").replace("\n", " ")


def row(values) -> str:
    return "| " + " | ".join(md(value) for value in values) + " |"


def write_inventory(connection) -> None:
    files = connection.execute("""
        SELECT file_id, document_id, publication_year, source_lang, detected_lang, is_canonical,
               page_count, parsed_tables, observations, size_bytes, title_hy, title_en, title_ru, url
        FROM v_sources ORDER BY document_id DESC, file_id
    """).fetchall()
    for lang, text in TEXT.items():
        lines = [f"# {text['inventory']}", "", text["generated"], "", row(text["headers"]), "|" + "---|" * len(text["headers"])]
        for file_id, doc_id, year, source, detected, canonical, pages, tables, observations, size, hy, en, ru, url in files:
            title = {"hy": hy, "en": en, "ru": ru}[lang] or hy
            lines.append(row([f"[{file_id}]({url})", year, f"{source}/{detected}", text["yes"] if canonical else "", pages,
                              tables, observations, round(size / 1024**2, 2), title]))
        (config.DOCS_DIR / lang / "inventory.md").write_text("\n".join(lines) + "\n", encoding="utf-8")

    documents = connection.execute("""
        SELECT d.document_id, d.publication_year, d.reference_year, d.family, f.file_id,
               d.title_hy, d.title_en, d.title_ru, d.page_hy,
               (SELECT count(*) FROM v_health_canonical o WHERE o.document_id = d.document_id) AS observations
        FROM meta_document d JOIN meta_file f ON f.document_id = d.document_id AND f.is_canonical
        ORDER BY d.document_id DESC
    """).fetchall()
    for lang, text in TEXT.items():
        lines = [f"# {text['documents']}", "", text["generated"], "", row(text["document_headers"]),
                 "|" + "---|" * len(text["document_headers"])]
        for doc_id, pub, ref, family, file_id, hy, en, ru, url, observations in documents:
            title = {"hy": hy, "en": en, "ru": ru}[lang] or hy
            lines.append(row([f"[{doc_id}]({url})", pub, ref, text["family"][family], file_id, observations, title]))
        (config.DOCS_DIR / lang / "documents.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


def write_sources(connection) -> None:
    stats = connection.execute("""
        SELECT (SELECT count(*) FROM meta_document), count(*), sum(size_bytes),
               (SELECT count(*) FROM meta_pdf_page), (SELECT count(*) FROM v_health_canonical)
        FROM meta_file
    """).fetchone()
    for lang, text in TEXT.items():
        lines = [f"# {text['sources']}", "", text["generated"], "",
                 text["sources_summary"].format(documents=stats[0], files=stats[1], size=stats[2] / 1024**2,
                                                pages=stats[3], observations=stats[4]), "",
                 f"[NIH statistical yearbooks]({config.SECTION_URL})", ""]
        lines.extend(f"- {note}" for note in text["source_notes"])
        (config.DOCS_DIR / lang / "sources.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


def write_quality(connection) -> None:
    checks = connection.execute("SELECT check_name, status, details FROM qc_summary ORDER BY check_name").fetchall()
    for lang, text in TEXT.items():
        lines = [f"# {text['quality']}", "", text["generated"], "", text["quality_intro"], "",
                 row(text["quality_headers"]), "|---|---|---|"]
        lines.extend(row(check) for check in checks)
        lines.append("")
        lines.extend(f"- {note}" for note in text["quality_notes"])
        (config.DOCS_DIR / lang / "data_quality.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


def write_dictionary(connection) -> None:
    objects = connection.execute("""
        SELECT table_name, 'table', comment FROM duckdb_tables() WHERE schema_name = 'main'
        UNION ALL SELECT view_name, 'view', comment FROM duckdb_views() WHERE schema_name = 'main' AND NOT internal
        ORDER BY 1
    """).fetchall()
    columns = connection.execute("""
        SELECT table_name, column_name, data_type, comment FROM duckdb_columns()
        WHERE schema_name = 'main' ORDER BY table_name, column_index
    """).fetchall()
    by_table = {}
    for table, name, data_type, comment in columns:
        by_table.setdefault(table, []).append((name, data_type, comment))
    lines = ["# Data dictionary", "",
             "Generated from DuckDB catalog comments by `make docs`; do not edit manually. Localized overviews are in [Armenian](hy/database.md), [English](en/database.md) and [Russian](ru/database.md).", ""]
    for prefix, title in PREFIXES:
        selected = [record for record in objects if record[0].startswith(prefix)]
        if not selected:
            continue
        lines.extend([f"## {title}", ""])
        for name, kind, comment in selected:
            count = connection.execute(f'SELECT count(*) FROM "{name}"').fetchone()[0]
            lines.extend([f"### `{name}` ({kind}, {count:,} rows)", "", md(comment) or "No description.", "",
                          "| column | type | description |", "|---|---|---|"])
            for column, data_type, column_comment in by_table.get(name, []):
                lines.append(row([f"`{column}`", data_type, column_comment]))
            lines.append("")
    (config.DOCS_DIR / "data_dictionary.md").write_text("\n".join(lines).rstrip() + "\n", encoding="utf-8")


def generate() -> None:
    if not config.DUCKDB_PATH.exists():
        raise FileNotFoundError("Build the database first")
    connection = duckdb.connect(str(config.DUCKDB_PATH), read_only=True)
    try:
        for lang in TEXT:
            (config.DOCS_DIR / lang).mkdir(parents=True, exist_ok=True)
        write_inventory(connection)
        write_sources(connection)
        write_quality(connection)
        write_dictionary(connection)
    finally:
        connection.close()
    log.info("Generated source inventories, quality reports and the data dictionary")
