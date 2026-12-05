# Maintenance

## Full refresh

Python 3.10+, Tesseract and network access are required for a full refresh.

```bash
make install
make all
make lint
```

The pipeline downloads the current catalogue and PDFs, OCRs pages without a text layer, extracts content, builds once to discover texts, aligns uniquely matched official bilingual tables, fills remaining translations, rebuilds, generates documentation and executes all notebooks. `make qc` must finish without `ERROR` and with complete required translations.

## Local rebuild

```bash
make extract       # uses checksum- and extractor-version-matched caches
make build         # no website or translation-service calls
make docs
make notebook
make qc
```

To refresh only the translation manifest without calling the service:

```bash
PYTHONPATH=src .venv/bin/python -m arm_nih_reports translate --offline
make build
```

## Source and cache ownership

- `data/raw/` and `data/catalog/` are the collected source snapshot.
- `data/ocr/` and `data/extract/` are derived caches keyed by source SHA-256. Delete the relevant cache after fixing its parser, or use `--force`; the extractor version is also checked.
- `data/tessdata/` contains locally downloaded `tessdata_fast` Armenian and English models. The OCR manifest stores their hashes.
- `data/arm_nih_reports.duckdb` is rebuilt atomically; do not edit it manually.

`0120_hy` is listed in `NATIVE_TABLES_DISABLED`: PyMuPDF 2.2 segfaults in `find_tables()` on this PDF. That file uses coordinate extraction instead. Re-test the native path after a PyMuPDF upgrade before removing the entry.

## Translations

`data/translations/labels.csv` is persistent. `official_pairs.csv` stores uniquely matched official bilingual labels with table-level evidence; alignment is not human review. Add corrections to `data/translations/overrides.csv` using the exact `source_lang` and `source_text`; then run `make translate` (existing overrides need no network), `make build`, `make docs` and `make notebook`. Overrides take precedence and are marked reviewed. Do not mark machine output as reviewed without actual review.

The default translation provider is the public Google endpoint. Alternatives are `make translate PROVIDER=googlecloud` with OAuth Application Default Credentials or `GOOGLE_ACCESS_TOKEN` (the current API does not accept API keys) and `make translate PROVIDER=openai` with `OPENAI_API_KEY`. These APIs may use quota or incur cost. Credentials are read only from the environment and are never written to the catalogue or database.

## Parser changes

Run a single file first:

```bash
PYTHONPATH=src .venv/bin/python -m arm_nih_reports extract --file 0184_hy --workers 1 --force
```

Inspect known pages and numeric coverage before a full run. Increment the extractor version when output semantics change. Never silently turn unparsed values into observations: retain them in `raw_numeric_token` with an explicit status.

## Release snapshots

Use `make snapshot` to verify/export every table and view as Parquet, create a SHA-256-verified ZStandard DuckDB and package raw sources plus Parquet into `data/release/`. Raw PDFs and the `.duckdb.zst` snapshot use Git LFS. `make clean && make decompress` restores the working DuckDB after checking the manifest. ZIP packages in `data/release/` are release assets and are not committed.

`make notebooks-generate` recreates all three notebooks from the shared template and clears outputs. Run `make notebook` afterwards. `make lab` opens the English notebook; use `make lab LANG=hy` or `LANG=ru` for the other languages. `make lab LANG=all` opens `docs/` with all three. Additional Jupyter options can be passed as `JUPYTER_ARGS`, for example `make lab JUPYTER_ARGS="--no-browser --port 8888"`.
