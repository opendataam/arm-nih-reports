import textwrap
from pathlib import Path

import nbformat

ROOT = Path(__file__).resolve().parents[1]

NARRATIVE = {
    "en": {
        "title": """# Armenia NIH health statistics: SQL and visualization

This executable notebook uses `data/arm_nih_reports.duckdb` in **read-only** mode. It covers the source inventory, trilingual labels, demography, life expectancy, mortality, morbidity, maternal and child health, malignant neoplasms, health resources and vaccination. Saved outputs make the notebook readable without running it; **Run → Run All Cells** reproduces every result.

See [sources](sources.md), [database](database.md), [data quality](data_quality.md) and the [data dictionary](../data_dictionary.md).""",
        "model": "## 1. Connection and data model\n\n`v_health_observation` contains every parsed language edition. `v_health_canonical` selects one preferred file per publication and prevents double counting of duplicate links. Values retain their published units. `period_year` is assigned only when a single year or date can be associated safely. If a translation is unavailable, examples visibly fall back to the source label; `qc_summary` still reports the gap.",
        "inventory": "## 2. Publications and extraction coverage\n\nThe following queries summarize all publication cards and files. `detected_lang` can differ from the language advertised by an English-labelled link. The canonical flag is descriptive metadata, not a judgement about the official status of a translation.",
        "translations": "## 3. Trilingual translation memory\n\nThe `translation` table preserves the source string, all three languages, the translation method and a separate human-review flag. Change `search_term` to find another concept. Machine translations are not represented as human-reviewed.",
        "demography": "## 4. Resident population by region\n\nTable 1 of publication 184 reports total, urban and rural population at the beginning of 2024–2026. This example selects the latest year and total population in thousand persons; Armenia as a whole is omitted from the regional chart only to keep its scale readable.",
        "life": "## 5. Life expectancy at birth\n\nTable 2 of publication 184 is a time series by sex. The unit is years. The chart uses the explicit `sex_code` and the translated sex dimension rather than parsing a displayed label.",
        "mortality": "## 6. Causes of death\n\nTable 4 of publication 184 shows the percentage structure of mortality by disease. The query selects the latest available year and the eight largest categories in that table; it does not compute a national rate or alter the published percentages.",
        "morbidity": "## 7. Morbidity by disease\n\nTable 7 of publication 184 reports morbidity in the population aged 15 and older per 100,000 population. The example compares the largest categories in the latest year. Always filter by `unit_code` when combining tables.",
        "maternal": "## 8. Maternal and child health\n\nThe first query lists the dedicated maternal-and-child publications. The second uses table 27 of publication 184 to show neonatal mortality. The plot selects the source column whose Armenian header contains `ցուցանիշ` (rate); the table also retains the absolute number of deaths.",
        "cancer": "## 9. Malignant neoplasms\n\nPublication 179 is the dedicated cancer yearbook. Table 4 contains ICD-10-labelled categories. This example selects the total end-year patient count, displays the ten largest categories and preserves the source row labels, including ICD codes.",
        "resources": "## 10. Health workforce\n\nTable 35 of publication 184 reports physicians and mid-level personnel from 2011 onward. The query keeps row labels as series names and years as the time axis.",
        "vaccination": "## 11. Vaccination coverage\n\nTable 30 of publication 184 reports vaccination coverage in percent. The chart compares the latest published values by vaccine. A percentage is not a vaccinated-person count.",
        "quality": "## 12. Quality and numeric-token accounting\n\n`qc_summary` records build checks. `v_numeric_coverage` accounts for numbers in tables, figures, contents and ordinary page text. Numbers not safe to assign to an indicator remain available with coordinates instead of being discarded.",
        "lineage": "## 13. From an analytical value to the PDF\n\nEvery observation retains `file_id`, page, table, row, column and source URL. The example returns one population value, its raw cell and the page text lines. Open the printed source URL or local PDF and compare the published cell.",
        "custom": "## 14. Adapt the queries\n\nUse the label search below as a starting point. Add filters for `document_id`, `table_number`, period, region, sex and unit. For all language editions use `v_health_observation`; for the consolidated analysis use `v_health_canonical`. Run `make notebook` from the repository root to regenerate saved outputs in all three languages.",
    },
    "ru": {
        "title": """# Статистика здравоохранения NIH Армении: SQL и визуализация

Эта исполняемая тетрадка использует `data/arm_nih_reports.duckdb` в режиме **только чтение**. Рассмотрены источники, трёхъязычные подписи, демография, ожидаемая продолжительность жизни, смертность, заболеваемость, здоровье матери и ребёнка, злокачественные новообразования, ресурсы здравоохранения и вакцинация. Сохранённые результаты можно читать без запуска; **Run → Run All Cells** воспроизводит все вычисления.

См. [источники](sources.md), [описание базы](database.md), [качество данных](data_quality.md) и [словарь данных](../data_dictionary.md).""",
        "model": "## 1. Подключение и модель данных\n\n`v_health_observation` содержит все разобранные языковые редакции, а `v_health_canonical` выбирает один основной файл на публикацию и исключает двойной счёт дублей. Единицы остаются исходными. `period_year` заполняется только при однозначной связи с годом или датой. Если перевод отсутствует, примеры явно показывают исходную подпись; пробел остаётся виден в `qc_summary`.",
        "inventory": "## 2. Публикации и полнота извлечения\n\nЗапросы суммируют все карточки и файлы. `detected_lang` может отличаться от языка, заявленного ссылкой «English». Основной файл — технический признак для сводного анализа, а не оценка официального статуса перевода.",
        "translations": "## 3. Трёхъязычная память переводов\n\nТаблица `translation` хранит исходную строку, три языка, метод и отдельный признак проверки человеком. Измените `search_term` для поиска другого понятия. Машинный перевод не выдаётся за проверенный.",
        "demography": "## 4. Постоянное население по регионам\n\nТаблица 1 публикации 184 содержит всё, городское и сельское население на начало 2024–2026 годов. Выбраны последний год и общая численность в тыс. человек. Армения в целом исключена только из регионального графика для читаемости масштаба.",
        "life": "## 5. Ожидаемая продолжительность жизни при рождении\n\nТаблица 2 публикации 184 — временной ряд по полу, в годах. График использует `sex_code` и трёхъязычный справочник, а не разбор отображаемой подписи.",
        "mortality": "## 6. Причины смерти\n\nТаблица 4 публикации 184 показывает процентную структуру смертности по болезням. Запрос выбирает последний год и восемь крупнейших категорий; коэффициенты не рассчитываются и проценты не изменяются.",
        "morbidity": "## 7. Заболеваемость по болезням\n\nТаблица 7 публикации 184 содержит заболеваемость населения 15 лет и старше на 100 000 человек. Сравниваются крупнейшие категории последнего года. При объединении таблиц всегда фильтруйте `unit_code`.",
        "maternal": "## 8. Здоровье матери и ребёнка\n\nПервый запрос показывает отдельные ежегодники по этой теме. Второй использует таблицу 27 публикации 184 о неонатальной смертности. Для графика выбран исходный столбец с армянским словом `ցուցանիշ` (показатель); абсолютное число смертей также сохранено.",
        "cancer": "## 9. Злокачественные новообразования\n\nПубликация 179 — отдельный онкологический ежегодник. Таблица 4 содержит категории МКБ-10. Выбрано общее число пациентов на конец года; показаны десять крупнейших категорий с исходными подписями и кодами.",
        "resources": "## 10. Кадры здравоохранения\n\nТаблица 35 публикации 184 содержит число врачей и среднего медицинского персонала с 2011 года. Подписи строк становятся названиями рядов, а годы образуют ось времени.",
        "vaccination": "## 11. Охват вакцинацией\n\nТаблица 30 публикации 184 содержит охват вакцинацией в процентах. График сравнивает последние значения по вакцинам. Проценты не являются числом привитых.",
        "quality": "## 12. Качество и учёт числовых токенов\n\n`qc_summary` содержит проверки сборки, а `v_numeric_coverage` — распределение чисел по таблицам, диаграммам, оглавлениям и тексту. Неоднозначные значения сохраняются с координатами, а не удаляются.",
        "lineage": "## 13. От аналитического значения к PDF\n\nКаждое наблюдение хранит файл, страницу, таблицу, строку, столбец и URL. Пример возвращает значение населения, исходную ячейку и строки страницы. Откройте указанный PDF и сравните опубликованное значение.",
        "custom": "## 14. Как изменить запросы\n\nНачните с поиска подписей ниже. Добавьте фильтры по документу, таблице, периоду, региону, полу и единицам. Для всех редакций используйте `v_health_observation`, для сводного анализа — `v_health_canonical`. Команда `make notebook` выполняет все три тетрадки и сохраняет результаты.",
    },
    "hy": {
        "title": """# ՀՀ ԱԱԻ առողջապահական վիճակագրություն․ SQL և պատկերացուցում

Այս գործարկվող նոթբուքը օգտագործում է `data/arm_nih_reports.duckdb`-ը **միայն ընթերցման** ռեժիմով։ Այն ներառում է աղբյուրները, եռալեզու պիտակները, ժողովրդագրությունը, կյանքի սպասվող տևողությունը, մահացությունը, հիվանդացությունը, մոր և մանկան առողջությունը, չարորակ նորագոյացությունները, առողջապահական ռեսուրսներն ու պատվաստումները։ Պահված արդյունքները կարելի է կարդալ առանց գործարկման, իսկ **Run → Run All Cells**-ը վերարտադրում է դրանք։

Տես՝ [աղբյուրներ](sources.md), [տվյալների բազա](database.md), [տվյալների որակ](data_quality.md) և [տվյալների բառարան](../data_dictionary.md)։""",
        "model": "## 1. Միացում և տվյալների մոդել\n\n`v_health_observation`-ը ներառում է բոլոր վերլուծված լեզվային տարբերակները, իսկ `v_health_canonical`-ը յուրաքանչյուր հրապարակման համար ընտրում է մեկ հիմնական ֆայլ և բացառում կրկնակի հաշվարկը։ Միավորները մնում են բնօրինակի։ `period_year`-ը լրացվում է միայն մեկ տարվա կամ ամսաթվի ապահով կապի դեպքում։ Թարգմանություն չլինելու դեպքում օրինակները ցուցադրում են բնօրինակ պիտակը, իսկ բացը մնում է տեսնելի `qc_summary`-ում։",
        "inventory": "## 2. Հրապարակումներ և հանման ծածկույթ\n\nՀարցումները ամփոփում են բոլոր հրապարակումների քարտերն ու ֆայլերը։ `detected_lang`-ը կարող է տարբերվել կայքում նշված անգլերեն հղումից։ Հիմնական ֆայլը տեխնիկական նշիչ է, ոչ թե թարգմանության պաշտոնական կարգավիճակի գնահատում։",
        "translations": "## 3. Եռալեզու թարգմանության հիշողություն\n\n`translation` աղյուսակը պահում է բնօրինակ տողը, երեք լեզուները, մեթոդը և մարդու կողմից ստուգման առանձին նշիչը։ Փոխեք `search_term`-ը այլ հասկացություն փնտրելու համար։ Մեքենական թարգմանությունը չի ներկայացվում որպես մարդու ստուգած։",
        "demography": "## 4. Մշտական բնակչությունն ըստ մարզերի\n\n184 հրապարակման աղյուսակ 1-ը ներկայացնում է ընդհանուր, քաղաքային և գյուղական բնակչությունը 2024–2026 թվականների սկզբին։ Ընտրված են վերջին տարին և ընդհանուր թիվը՝ հազար մարդով։ Հայաստանի հանրագումարը բացառված է միայն մարզային գծապատկերից՝ մասշտաբը ընթեռնելի պահելու համար։",
        "life": "## 5. Կյանքի սպասվող տևողությունը ծնվելիս\n\n184 հրապարակման աղյուսակ 2-ը ժամանակային շարք է ըստ սեռի՝ տարիներով։ Գծապատկերը օգտագործում է `sex_code`-ը և եռալեզու տեղեկատուն, ոչ թե ցուցադրվող տեքստի վերլուծություն։",
        "mortality": "## 6. Մահացության պատճառներ\n\n184 հրապարակման աղյուսակ 4-ը ցույց է տալիս մահացության տոկոսային կառուցվածքն ըստ հիվանդությունների։ Ընտրված են վերջին տարին և ութ խոշորագույն խմբերը. տոկոսները չեն փոխակերպվում։",
        "morbidity": "## 7. Հիվանդացությունն ըստ հիվանդությունների\n\n184 հրապարակման աղյուսակ 7-ը ներկայացնում է 15 տարեկան և բարձր բնակչության հիվանդացությունը 100 000 բնակչի հաշվով։ Համեմատվում են վերջին տարվա խոշորագույն խմբերը։ Աղյուսակները միավորելիս միշտ զտեք `unit_code`-ով։",
        "maternal": "## 8. Մոր և մանկան առողջություն\n\nԱռաջին հարցումը ցուցադրում է առանձին մոր և մանկան առողջության տարեգրքերը։ Երկրորդը օգտագործում է 184 հրապարակման աղյուսակ 27-ը՝ նորածնային մահացության վերաբերյալ։ Գծապատկերի համար ընտրված է `ցուցանիշ` բառը պարունակող բնօրինակ սյունակը. մահերի բացարձակ թիվը նույնպես պահված է։",
        "cancer": "## 9. Չարորակ նորագոյացություններ\n\n179 հրապարակումը չարորակ նորագոյացությունների առանձին տարեգիրք է։ Աղյուսակ 4-ը պարունակում է ՀՄԴ-10 ծածկագրերով խմբեր։ Ընտրված է տարեվերջին պացիենտների ընդհանուր թիվը և ցուցադրված են տասը խոշորագույն խմբերը՝ բնօրինակ պիտակներով և ծածկագրերով։",
        "resources": "## 10. Առողջապահական կադրեր\n\n184 հրապարակման աղյուսակ 35-ը ներկայացնում է բժիշկների և միջին բուժանձնակազմի թիվը 2011 թվականից։ Տողերի պիտակները դառնում են շարքերի անուններ, իսկ տարիները՝ ժամանակի առանցք։",
        "vaccination": "## 11. Պատվաստումներում ընդգրկվածություն\n\n184 հրապարակման աղյուսակ 30-ը ներկայացնում է պատվաստումների ընդգրկվածությունը տոկոսներով։ Գծապատկերը համեմատում է վերջին արժեքները ըստ պատվաստանյութերի։ Տոկոսը պատվաստվածների թիվը չէ։",
        "quality": "## 12. Որակ և թվային տոքենների հաշվառում\n\n`qc_summary`-ը պարունակում է կառուցման ստուգումները, իսկ `v_numeric_coverage`-ը՝ թվերի բաշխումը աղյուսակների, գծապատկերների, բովանդակության և տեքստի մեջ։ Անորոշ արժեքները պահվում են կոորդինատներով, ոչ թե ջնջվում։",
        "lineage": "## 13. Վերլուծական արժեքից դեպի PDF\n\nՅուրաքանչյուր դիտարկում պահում է ֆայլը, էջը, աղյուսակը, տողը, սյունակը և URL-ը։ Օրինակը վերադարձնում է բնակչության արժեք, բնօրինակ բջիջ և էջի տեքստի տողեր։ Բացեք PDF-ը և համեմատեք արժեքը։",
        "custom": "## 14. Հարցումների փոփոխություն\n\nՍկսեք ստորև ներկայացված պիտակների որոնումից։ Ավելացրեք զտիչներ ըստ փաստաթղթի, աղյուսակի, ժամանակաշրջանի, մարզի, սեռի և միավորի։ Բոլոր տարբերակների համար օգտագործեք `v_health_observation`, իսկ ամփոփ վերլուծության համար՝ `v_health_canonical`։ `make notebook` հրամանը գործարկում է երեք նոթբուքերը և պահում արդյունքները։",
    },
}

PLOT = {
    "en": {"population": "Resident population by region", "life": "Life expectancy at birth", "mortality": "Largest causes in the mortality structure",
           "morbidity": "Largest morbidity categories", "neonatal": "Neonatal mortality rate", "cancer": "Largest malignant-neoplasm categories",
           "resources": "Health workforce", "vaccination": "Vaccination coverage", "year": "Year", "region": "Region", "category": "Category",
           "thousand": "Thousand persons", "years": "Years", "percent": "Percent", "rate1000": "Per 1,000 live births", "rate100000": "Per 100,000 population",
           "count": "Count", "search": "population", "closed": "Connection closed."},
    "ru": {"population": "Постоянное население по регионам", "life": "Ожидаемая продолжительность жизни", "mortality": "Крупнейшие причины в структуре смертности",
           "morbidity": "Крупнейшие категории заболеваемости", "neonatal": "Показатель неонатальной смертности", "cancer": "Крупнейшие категории злокачественных новообразований",
           "resources": "Кадры здравоохранения", "vaccination": "Охват вакцинацией", "year": "Год", "region": "Регион", "category": "Категория",
           "thousand": "Тыс. человек", "years": "Годы", "percent": "Процент", "rate1000": "На 1 000 живорождённых", "rate100000": "На 100 000 населения",
           "count": "Число", "search": "населени", "closed": "Соединение закрыто."},
    "hy": {"population": "Մշտական բնակչությունն ըստ մարզերի", "life": "Կյանքի սպասվող տևողություն", "mortality": "Մահացության կառուցվածքի խոշորագույն պատճառներ",
           "morbidity": "Հիվանդացության խոշորագույն խմբեր", "neonatal": "Նորածնային մահացության ցուցանիշ", "cancer": "Չարորակ նորագոյացությունների խոշորագույն խմբեր",
           "resources": "Առողջապահական կադրեր", "vaccination": "Պատվաստումներում ընդգրկվածություն", "year": "Տարի", "region": "Մարզ", "category": "Խումբ",
           "thousand": "Հազար մարդ", "years": "Տարի", "percent": "Տոկոս", "rate1000": "1000 կենդանածինի հաշվով", "rate100000": "100 000 բնակչի հաշվով",
           "count": "Թիվ", "search": "բնակչ", "closed": "Միացումը փակված է։"},
}


def code(value: str) -> str:
    return textwrap.dedent(value).strip()


def add_notebook_section(notebook, narrative: str, source: str) -> None:
    notebook.cells.append(nbformat.v4.new_markdown_cell(narrative))
    notebook.cells.append(nbformat.v4.new_code_cell(code(source)))


def build_notebook(lang: str):
    text = NARRATIVE[lang]
    ROW = f"coalesce(row_label_{lang}, row_label_raw)"
    COL = f"coalesce(column_label_{lang}, column_label_raw)"
    TITLE = f"coalesce(table_title_{lang}, table_title_raw)"
    REGION = f"region_{lang}"
    SEX = f"sex_{lang}"
    notebook = nbformat.v4.new_notebook()
    notebook.metadata.update({"kernelspec": {"name": "python3", "display_name": "Python 3 (ipykernel)", "language": "python"},
                              "language_info": {"name": "python"}})
    notebook.cells.append(nbformat.v4.new_markdown_cell(text["title"]))
    add_notebook_section(notebook, text["model"], f"""
        from pathlib import Path
        import textwrap
        import duckdb
        import matplotlib.pyplot as plt
        import pandas as pd
        from IPython.display import display

        ROOT = next((path for path in (Path.cwd(), *Path.cwd().parents) if (path / "pyproject.toml").exists()), None)
        if ROOT is None:
            raise RuntimeError("Repository root was not found")
        DB_PATH = ROOT / "data" / "arm_nih_reports.duckdb"
        if not DB_PATH.exists():
            raise FileNotFoundError("Run `make build` from the repository root first")
        con = duckdb.connect(str(DB_PATH), read_only=True)

        def query(sql, params=None):
            return con.execute(sql, params or []).df()

        LANG = "{lang}"
        ROW = "coalesce(row_label_" + LANG + ", row_label_raw)"
        COL = "coalesce(column_label_" + LANG + ", column_label_raw)"
        TITLE = "coalesce(table_title_" + LANG + ", table_title_raw)"
        REGION = "region_" + LANG
        SEX = "sex_" + LANG
        PLOT = {PLOT[lang]!r}
        plt.rcParams.update({{"figure.figsize": (10, 5), "font.size": 10, "axes.titleweight": "bold"}})

        def barh(frame, label, value, title, xlabel):
            labels = [textwrap.shorten(str(item), width=55, placeholder="…") for item in frame[label]]
            fig, ax = plt.subplots(figsize=(10, max(3, len(frame) * 0.42)))
            ax.barh(labels, frame[value], color="#2878a5")
            ax.invert_yaxis()
            ax.set_title(title)
            ax.set_xlabel(xlabel)
            ax.grid(axis="x", alpha=0.2)
            plt.tight_layout()
            plt.show()

        def show(frame):
            display(frame)
            if frame.empty:
                raise AssertionError("The documented example returned no rows")
    """)
    add_notebook_section(notebook, text["inventory"], f"""
        summary = query('''
            SELECT count(DISTINCT document_id) AS documents, count(*) AS files,
                   sum(page_count) AS pages, sum(observations) AS observations_all_editions,
                   count(*) FILTER (WHERE is_canonical) AS canonical_files
            FROM v_sources
        ''')
        show(summary)
        families = query('''
            SELECT family, count(DISTINCT document_id) AS documents,
                   count(*) FILTER (WHERE is_canonical) AS canonical_files,
                   sum(observations) FILTER (WHERE is_canonical) AS observations
            FROM v_sources GROUP BY family ORDER BY family
        ''')
        show(families)
        documents = query('''
            SELECT document_id, publication_year, reference_year, file_id, parsed_tables, observations,
                   title_{lang} AS title, url
            FROM v_sources WHERE is_canonical ORDER BY document_id DESC
        ''')
        show(documents)
    """)
    add_notebook_section(notebook, text["translations"], """
        search_term = PLOT["search"]
        labels = query('''
            SELECT source_lang, source_text, hy, en, ru, method, reviewed
            FROM translation
            WHERE hy ILIKE '%' || ? || '%' OR en ILIKE '%' || ? || '%' OR ru ILIKE '%' || ? || '%'
            ORDER BY source_lang, source_text LIMIT 25
        ''', [search_term, search_term, search_term])
        show(labels)
        show(query("SELECT * FROM v_translation_coverage ORDER BY source_lang"))
    """)
    add_notebook_section(notebook, text["demography"], f"""
        population = query('''
            SELECT region_code, {REGION} AS region, period_year, value, unit_code, table_id, page_number
            FROM v_health_canonical
            WHERE document_id = 184 AND table_number = '1' AND sex_code = 'total'
              AND unit_code = 'thousand_persons'
              AND period_year = (SELECT max(period_year) FROM v_health_canonical
                                 WHERE document_id = 184 AND table_number = '1')
            ORDER BY value DESC
        ''')
        show(population)
        regional = population[population.region_code != "AM"]
        barh(regional, "region", "value", PLOT["population"], PLOT["thousand"])
    """)
    add_notebook_section(notebook, text["life"], f"""
        life = query('''
            SELECT period_year, {SEX} AS sex, sex_code, value
            FROM v_health_canonical
            WHERE document_id = 184 AND table_number = '2' AND unit_code = 'years'
              AND period_year IS NOT NULL AND sex_code IN ('total', 'male', 'female')
            ORDER BY period_year, sex_code
        ''')
        show(life.tail(15))
        life_recent = life[life.period_year >= 2000]
        fig, ax = plt.subplots()
        for sex_code, group in life_recent.groupby("sex_code"):
            ax.plot(group.period_year, group.value, marker="o", markersize=3, label=group.sex.iloc[0])
        ax.set(title=PLOT["life"], xlabel=PLOT["year"], ylabel=PLOT["years"])
        ax.legend()
        ax.grid(alpha=0.2)
        plt.tight_layout()
        plt.show()
    """)
    add_notebook_section(notebook, text["mortality"], f"""
        mortality = query('''
            WITH latest AS (SELECT max(period_year) AS year FROM v_health_canonical
                            WHERE document_id = 184 AND table_number = '4')
            SELECT {ROW} AS disease, period_year, value, unit_code
            FROM v_health_canonical, latest
            WHERE document_id = 184 AND table_number = '4' AND period_year = latest.year
              AND unit_code = 'percent' AND {ROW} IS NOT NULL
            ORDER BY value DESC LIMIT 8
        ''')
        show(mortality)
        barh(mortality, "disease", "value", PLOT["mortality"], PLOT["percent"])
    """)
    add_notebook_section(notebook, text["morbidity"], f"""
        morbidity = query('''
            WITH latest AS (SELECT max(period_year) AS year FROM v_health_canonical
                            WHERE document_id = 184 AND table_number = '7')
            SELECT {ROW} AS disease, period_year, value, unit_code
            FROM v_health_canonical, latest
            WHERE document_id = 184 AND table_number = '7' AND period_year = latest.year
              AND unit_code = 'per_100000' AND {ROW} IS NOT NULL
              AND row_label_raw NOT ILIKE 'ընդամենը%'
            ORDER BY value DESC LIMIT 8
        ''')
        show(morbidity)
        barh(morbidity, "disease", "value", PLOT["morbidity"], PLOT["rate100000"])
    """)
    add_notebook_section(notebook, text["maternal"], f"""
        maternal_books = query('''
            SELECT document_id, table_number, {TITLE} AS table_title, count(*) AS values
            FROM v_health_canonical WHERE family = 'maternal_child_health'
            GROUP BY document_id, table_number, {TITLE} ORDER BY document_id DESC, values DESC
        ''')
        show(maternal_books.head(30))
        neonatal = query('''
            SELECT period_year, {COL} AS measure, column_label_raw, value, unit_code
            FROM v_health_canonical
            WHERE document_id = 184 AND table_number = '27' AND period_year IS NOT NULL
            ORDER BY period_year, measure
        ''')
        show(neonatal)
        neonatal_rate = neonatal[neonatal.column_label_raw.str.contains("ցուցանիշ", na=False)]
        if neonatal_rate.empty:
            raise AssertionError("Neonatal rate column was not found")
        fig, ax = plt.subplots()
        ax.plot(neonatal_rate.period_year, neonatal_rate.value, marker="o", color="#9b4c70")
        ax.set(title=PLOT["neonatal"], xlabel=PLOT["year"], ylabel=PLOT["rate1000"])
        ax.grid(alpha=0.2)
        plt.tight_layout()
        plt.show()
    """)
    add_notebook_section(notebook, text["cancer"], f"""
        cancer = query('''
            SELECT {ROW} AS category, period_year, value, unit_code, table_id, page_number
            FROM v_health_canonical
            WHERE document_id = 179 AND table_number = '4' AND unit_code = 'count'
              AND column_label_raw LIKE 'Տարեվերջին%ընդամենը' AND {ROW} IS NOT NULL
              AND row_label_raw NOT LIKE 'ՉՆ-ընդամենը%'
            ORDER BY value DESC LIMIT 10
        ''')
        show(cancer)
        barh(cancer, "category", "value", PLOT["cancer"], PLOT["count"])
    """)
    add_notebook_section(notebook, text["resources"], f"""
        workforce = query('''
            SELECT period_year, {ROW} AS personnel, value, unit_code
            FROM v_health_canonical
            WHERE document_id = 184 AND table_number = '35' AND period_year IS NOT NULL
            ORDER BY period_year, personnel
        ''')
        show(workforce)
        fig, ax = plt.subplots()
        for personnel, group in workforce.groupby("personnel", dropna=False):
            ax.plot(group.period_year, group.value, marker="o", markersize=3, label=str(personnel))
        ax.set(title=PLOT["resources"], xlabel=PLOT["year"], ylabel=PLOT["count"])
        ax.legend()
        ax.grid(alpha=0.2)
        plt.tight_layout()
        plt.show()
    """)
    add_notebook_section(notebook, text["vaccination"], f"""
        vaccination = query('''
            WITH latest AS (SELECT max(period_year) AS year FROM v_health_canonical
                            WHERE document_id = 184 AND table_number = '30')
            SELECT {ROW} AS vaccine, period_year, value, unit_code
            FROM v_health_canonical, latest
            WHERE document_id = 184 AND table_number = '30' AND period_year = latest.year
              AND unit_code = 'percent' AND {ROW} IS NOT NULL
            ORDER BY value DESC
        ''')
        show(vaccination)
        barh(vaccination, "vaccine", "value", PLOT["vaccination"], PLOT["percent"])
    """)
    add_notebook_section(notebook, text["quality"], """
        quality = query("SELECT check_name, status, details FROM qc_summary ORDER BY check_name")
        show(quality)
        coverage = query('''
            SELECT file_id, numeric_tokens, observation_tokens, classified_table_tokens,
                   figure_tokens, contents_tokens, unparsed_table_tokens, page_text_tokens
            FROM v_numeric_coverage WHERE is_canonical ORDER BY file_id
        ''')
        show(coverage)
    """)
    add_notebook_section(notebook, text["lineage"], """
        lineage = query('''
            SELECT value, source_cell_text, file_id, table_id, page_number, row_index, col_index,
                   source_url, source_local_path
            FROM v_health_canonical
            WHERE document_id = 184 AND table_number = '1' AND region_code = 'AM'
              AND sex_code = 'total'
            ORDER BY period_year DESC LIMIT 1
        ''')
        show(lineage)
        selected = lineage.iloc[0]
        original_lines = query('''
            SELECT line_index, text, bbox FROM raw_pdf_line
            WHERE file_id = ? AND page_number = ? ORDER BY line_index LIMIT 25
        ''', [selected.file_id, int(selected.page_number)])
        show(original_lines)
        print(selected.source_url)
    """)
    add_notebook_section(notebook, text["custom"], f"""
        custom_search = PLOT["search"]
        custom = query('''
            SELECT DISTINCT document_id, table_number, {TITLE} AS table_title, {ROW} AS row_label
            FROM v_health_canonical
            WHERE {TITLE} ILIKE '%' || ? || '%' OR {ROW} ILIKE '%' || ? || '%'
            ORDER BY document_id DESC, table_number, row_label LIMIT 50
        ''', [custom_search, custom_search])
        show(custom)
        con.close()
        print(PLOT["closed"])
    """)
    return notebook


if __name__ == "__main__":
    for language in NARRATIVE:
        path = ROOT / "docs" / language / "examples.ipynb"
        path.parent.mkdir(parents=True, exist_ok=True)
        nbformat.write(build_notebook(language), path)
        print(path)
