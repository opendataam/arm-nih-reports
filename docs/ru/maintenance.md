# Сопровождение

## Полное обновление

Требуются Python 3.10+, Tesseract и доступ к сети.

```bash
make install
make all
make lint
```

Конвейер скачивает каталог и PDF, выполняет OCR страниц без текстового слоя, извлекает содержимое, собирает базу для поиска строк, сопоставляет однозначные официальные двуязычные таблицы, дополняет оставшиеся переводы, пересобирает базу, документацию и тетрадки. `make qc` должен завершиться без `ERROR` и с полным обязательным переводом.

## Локальная пересборка

```bash
make extract       # кэш проверяется по SHA-256 и версии извлечения
make build         # без обращений к сайту и сервису переводов
make docs
make notebook
make qc
```

Обновление манифеста переводов без сети:

```bash
PYTHONPATH=src .venv/bin/python -m arm_nih_reports translate --offline
make build
```

## Источники и кэши

- `data/raw/`, `data/catalog/` — собранный снимок источников.
- `data/ocr/`, `data/extract/` — производные кэши, связанные с SHA-256. После исправления парсера удалите нужный кэш или используйте `--force`; проверяется и версия извлечения.
- `data/tessdata/` — локальные армянская и английская модели `tessdata_fast`; их хеши записаны в OCR-манифесте.
- `data/arm_nih_reports.duckdb` пересобирается атомарно и не редактируется вручную.

`0120_hy` указан в `NATIVE_TABLES_DISABLED`: PyMuPDF 2.2 завершается с segfault в `find_tables()` на этом PDF. Файл обрабатывается координатным методом. После обновления PyMuPDF проверьте нативный путь перед удалением исключения.

## Переводы

`data/translations/labels.csv` — постоянная память. `official_pairs.csv` хранит однозначно сопоставленные официальные двуязычные подписи и доказательства на уровне таблиц; выравнивание не является проверкой человеком. Исправления добавляйте в `data/translations/overrides.csv` с точными `source_lang` и `source_text`; затем выполните `make translate`, `make build`, `make docs`, `make notebook`. Для существующих overrides сеть не нужна. Они имеют приоритет и отметку проверки. Не отмечайте машинный перевод как проверенный без реальной проверки.

По умолчанию используется публичный Google endpoint. Альтернативы: `make translate PROVIDER=googlecloud` с OAuth Application Default Credentials или `GOOGLE_ACCESS_TOKEN` (текущий API не принимает API key) и `make translate PROVIDER=openai` с `OPENAI_API_KEY`. Они могут расходовать квоту или средства. Ключи читаются только из окружения и не записываются в каталог или базу.

## Изменение парсера

Сначала обработайте один файл:

```bash
PYTHONPATH=src .venv/bin/python -m arm_nih_reports extract --file 0184_hy --workers 1 --force
```

Проверьте известные страницы и покрытие чисел до полного запуска. Увеличивайте версию извлечения при изменении семантики. Не превращайте неразобранные значения в наблюдения без основания: сохраняйте их в `raw_numeric_token` с явным статусом.

## Снимки для релизов

`make snapshot` проверяет/экспортирует все таблицы и представления в Parquet, создаёт DuckDB ZStandard с проверкой SHA-256 и упаковывает исходники и Parquet в `data/release/`. PDF и `.duckdb.zst` используют Git LFS. `make clean && make decompress` восстанавливает рабочую базу с проверкой манифеста. ZIP-файлы в `data/release/` являются release assets и не коммитятся.

`make notebooks-generate` пересоздаёт три тетрадки и очищает результаты. Затем выполните `make notebook`. `make lab` открывает английскую тетрадь; используйте `make lab LANG=hy` или `LANG=ru` для других языков. `make lab LANG=all` открывает `docs/` со всеми тремя. Дополнительные параметры передаются через `JUPYTER_ARGS`, например `make lab JUPYTER_ARGS="--no-browser --port 8888"`.
