# Статистические ежегодники NIH Армении

[English](README.md) | [Հայերեն](README.hy.md) | **Русский**

Воспроизводимый сборщик, трёхъязычная база [DuckDB](https://duckdb.org/) и исполняемая документация для [статистических ежегодников Аналитического центра здравоохранения](https://nih.am/am/subdivisions/health_analytical_center?block=statistical_yearbooks) Национального института здравоохранения Армении (NIH).

Снимок содержит **21 публикацию, 38 PDF-ссылок и 7 693 страницы**, включая отдельные английские редакции, где они есть. База содержит **1 159 281 наблюдение** (611 330 canonical) и **1 411 209 числовых токенов**. За основу взяты происхождение данных, память переводов и исполняемые тетрадки `arm-tax-stats`; добавлены геометрия PDF-таблиц и OCR.

## Результаты

- `data/arm_nih_reports.duckdb` — наблюдения, трёхъязычные строки, страницы/ячейки источников и проверки качества;
- `data/raw/` — исходные HTML и PDF;
- `data/catalog/` — URL, метаданные, размеры и SHA-256;
- `data/translations/` — постоянная память hy/en/ru и ручная терминология;
- `docs/en`, `docs/hy`, `docs/ru` — документация и `examples.ipynb` на каждом языке;
- `src/`, `sql/`, `scripts/` — сбор, извлечение, перевод, сборка и тетрадки.

## Сборка

Требуется Python 3.10+. Полному обновлению также нужны Tesseract и сеть. `make install` использует `uv`, если он установлен.

```bash
make install
make all
make qc
```

Локальная пересборка без обращений к NIH и сервису переводов:

```bash
make extract
make build
make docs
make notebook
make qc
```

Первая сборка находит строки для перевода. `make align` получает английские эквиваленты из однозначно сопоставленных официальных двуязычных таблиц по числовым последовательностям. `make translate` дополняет только оставшиеся переводы через публичный Google Translate endpoint. Ручные записи `data/translations/overrides.csv` имеют приоритет. Машинный перевод помечается и не считается проверенным человеком. Доступны `make translate PROVIDER=googlecloud` с OAuth Application Default Credentials или `GOOGLE_ACCESS_TOKEN` (текущий Cloud Translation API не принимает API key) и `make translate PROVIDER=openai` с `OPENAI_API_KEY`; возможны расходы/квота, ключи не сохраняются.

## Снимки и релизы

PDF и сжатый DuckDB хранятся через Git LFS. `make snapshot` экспортирует все таблицы/представления в проверенный Parquet, сжимает DuckDB с ZStandard и создаёт ZIP исходников и Parquet в `data/release/`. Восстановление рабочей базы: `make clean && make decompress` из `data/arm_nih_reports.duckdb.zst`. Опубликованные файлы доступны в [GitHub Releases](https://github.com/opendataam/arm-nih-reports/releases).

## Запрос

```bash
duckdb data/arm_nih_reports.duckdb -readonly -c "
SELECT period_year, region_ru, value, unit_ru, source_url, page_number
FROM v_health_canonical
WHERE document_id = 184 AND table_number = '1'
  AND sex_code = 'total' AND unit_code = 'thousand_persons'
ORDER BY period_year, region_ru"
```

`v_health_canonical` — основная сводная коллекция; `v_health_observation` — все разобранные языковые редакции. Единицы не преобразуются. Числа, которые нельзя безопасно связать с показателем, сохраняются в `raw_numeric_token` с координатами и статусом.

## Jupyter Notebook

- [English](docs/en/examples.ipynb)
- [Հայերեն](docs/hy/examples.ipynb)
- [Русский](docs/ru/examples.ipynb)

Тетрадки содержат реальные SQL-результаты и графики по демографии, продолжительности жизни, смертности, заболеваемости, здоровью матери и ребёнка, онкологии, кадрам и вакцинации, а также поиск на трёх языках, качество и происхождение значений. Выполнить все: `make notebook`. Команда `make lab` открывает английскую тетрадь, `make lab LANG=ru` — русскую, `make lab LANG=hy` — армянскую, а `make lab LANG=all` — каталог `docs/` со всеми тремя.

## Структура

```
├── Makefile
├── pyproject.toml
├── src/arm_nih_reports/       каталог, скачивание, OCR, PDF, нормализация, переводы, сборка
├── sql/                      схема, представления и качество
├── scripts/                  генерация и выполнение трёхъязычных тетрадок
├── data/
│   ├── catalog/              манифесты источников
│   ├── raw/                  исходные HTML и PDF
│   ├── translations/         память переводов и overrides
│   ├── ocr/, extract/        производные кэши, игнорируются git
│   └── arm_nih_reports.duckdb
└── docs/
    ├── en/, hy/, ru/         руководства, инвентари, качество и тетрадки
    └── data_dictionary.md    автоматический словарь таблиц и полей
```

## Текущий статус перевода

**Полный машинный перевод в этом снимке не завершён.** Из 22 390 обязательных строк английский доступен для 6 926 армянских исходников, русский — для 26; армянский доступен для 1 221 английской строки, русский — для 18. Сохранены 6 686 официальных двуязычных пар и 53 записи ручного glossary. Публичный Google возвращает HTTP 429, OpenAI сообщает `credit_balance_exhausted`, а Google Cloud требует OAuth credentials, которые пока не настроены. Поэтому `make qc` не проходит обязательную проверку `translation_completeness`. В тетрадках при необходимости явно показывается исходная подпись.

После настройки Google OAuth (Application Default Credentials или `GOOGLE_ACCESS_TOKEN`) продолжите:

```bash
make translate PROVIDER=googlecloud
make build && make docs && make notebook && make qc
```

## Ограничения

- Часть ссылок «English» содержит армянский или идентичный PDF; поэтому хранятся `source_lang` и `detected_lang`.
- Армянские ежегодники 2017 и 2018 годов — сканы. OCR-текст и уверенность сохранены; основные наблюдения могут идти из английских текстовых редакций.
- Используются векторные сетки, геометрия текста и нормализация поворота. Диаграммы и неоднозначные числа остаются доступны как токены.
- `topic` — вычисленная навигационная категория; название и единица источника авторитетны.
- Лицензия на код репозитория не выбрана; права на документы остаются у NIH и издателей.

Документация: [источники](docs/ru/sources.md) · [публикации](docs/ru/documents.md) · [файлы](docs/ru/inventory.md) · [база](docs/ru/database.md) · [качество](docs/ru/data_quality.md) · [сопровождение](docs/ru/maintenance.md).
