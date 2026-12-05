# ՀՀ ԱԱԻ առողջապահական վիճակագրական տարեգրքեր

[English](README.md) | **Հայերեն** | [Русский](README.ru.md)

Վերարտադրելի հավաքիչ, եռալեզու [DuckDB](https://duckdb.org/) բազա և գործարկվող փաստաթղթեր Հայաստանի առողջապահության ազգային ինստիտուտի (ԱԱԻ) [Առողջապահական վերլուծական կենտրոնի վիճակագրական տարեգրքերի](https://nih.am/am/subdivisions/health_analytical_center?block=statistical_yearbooks) համար։

Հավաքածուն ներառում է **21 հրապարակում, 38 PDF հղում և 7 693 էջ**՝ հասանելի անգլերեն տարբերակներով։ Բազան պարունակում է **1 159 281 դիտարկում** (611 330 canonical) և **1 411 209 թվային տոքեն**։ `arm-tax-stats`-ից օգտագործված են աղբյուրի հետքայնությունը, թարգմանության հիշողությունն ու գործարկվող նոթբուքերը. ավելացված են PDF աղյուսակների երկրաչափությունն ու OCR-ը։

## Արդյունքներ

- `data/arm_nih_reports.duckdb`՝ դիտարկումներ, եռալեզու տողեր, աղբյուրի էջեր/բջիջներ և որակի ստուգումներ,
- `data/raw/`՝ բնօրինակ HTML և PDF ֆայլեր,
- `data/catalog/`՝ URL-ներ, մետատվյալներ, չափեր և SHA-256 գումարներ,
- `data/translations/`՝ hy/en/ru մշտական հիշողություն և ձեռքի տերմինաբանություն,
- `docs/en`, `docs/hy`, `docs/ru`՝ փաստաթղթեր և `examples.ipynb` յուրաքանչյուր լեզվով,
- `src/`, `sql/`, `scripts/`՝ հավաքման, հանման, թարգմանության, կառուցման և նոթբուքերի կոդ։

## Կառուցում

Անհրաժեշտ է Python 3.10+։ Ամբողջական թարմացման համար պետք են նաև Tesseract և ցանց։ `make install`-ը հասանելիության դեպքում օգտագործում է `uv`։

```bash
make install
make all
make qc
```

Տեղային վերակառուցում՝ առանց ԱԱԻ կայքի և թարգմանության ծառայության կանչերի.

```bash
make extract
make build
make docs
make notebook
make qc
```

Առաջին կառուցումը հայտնաբերում է թարգմանվող տողերը։ `make align`-ը ստանում է անգլերեն համարժեքները պաշտոնական երկլեզու աղյուսակների եզակի թվային համընկնումներից։ `make translate`-ը լրացնում է միայն մնացած թարգմանությունները Google Translate-ի հանրային endpoint-ով։ `data/translations/overrides.csv`-ի ձեռքի գրառումներն ունեն առաջնություն։ Մեքենական թարգմանությունը նշվում է և չի համարվում մարդու ստուգած։ Հնարավոր են `make translate PROVIDER=googlecloud`՝ OAuth Application Default Credentials կամ `GOOGLE_ACCESS_TOKEN`-ով (ընթացիկ Cloud Translation API-ն API key չի ընդունում) և `make translate PROVIDER=openai`՝ `OPENAI_API_KEY`-ով. դրանք կարող են օգտագործել քվոտա կամ վճար, բանալիները չեն պահվում։

## Պատկերներ և հրապարակումներ

PDF-ները և սեղմված DuckDB-ը պահվում են Git LFS-ով։ `make snapshot`-ը արտահանում է բոլոր աղյուսակներն ու տեսքերը ստուգված Parquet-ով, սեղմում DuckDB-ը ZStandard-ով և ստեղծում է աղբյուրների ու Parquet ZIP ֆայլեր `data/release/`-ում։ Աշխատանքային բազան վերականգնելու համար՝ `make clean && make decompress`՝ `data/arm_nih_reports.duckdb.zst`-ից։ Հրապարակված ֆայլերը հասանելի են [GitHub Releases](https://github.com/opendataam/arm-nih-reports/releases) բաժնում։

## Հարցում

```bash
duckdb data/arm_nih_reports.duckdb -readonly -c "
SELECT period_year, region_hy, value, unit_hy, source_url, page_number
FROM v_health_canonical
WHERE document_id = 184 AND table_number = '1'
  AND sex_code = 'total' AND unit_code = 'thousand_persons'
ORDER BY period_year, region_hy"
```

Օգտագործեք `v_health_canonical` ամփոփ հավաքածուի և `v_health_observation` բոլոր լեզվային տարբերակների համար։ Միավորները չեն փոխակերպվում։ Ցուցանիշին ապահով կապված չլինելու դեպքում թվերը պահվում են `raw_numeric_token`-ում՝ կոորդինատներով և կարգավիճակով։

## Jupyter Notebook

- [English](docs/en/examples.ipynb)
- [Հայերեն](docs/hy/examples.ipynb)
- [Русский](docs/ru/examples.ipynb)

Նոթբուքերը ներառում են իրական SQL արդյունքներ և գծապատկերներ ժողովրդագրության, կյանքի սպասվող տևողության, մահացության, հիվանդացության, մոր և մանկան առողջության, չարորակ նորագոյացությունների, կադրերի և պատվաստումների վերաբերյալ, ինչպես նաև եռալեզու որոնում, որակի ստուգումներ և PDF հետքայնություն։ Գործարկել բոլորը՝ `make notebook`։ `make lab`-ը բացում է անգլերեն նոթբուքը, `make lab LANG=hy`՝ հայերենը, `make lab LANG=ru`՝ ռուսերենը, իսկ `make lab LANG=all`-ը՝ `docs/` պանակը՝ երեք նոթբուքերով։

## Կառուցվածք

```
├── Makefile
├── pyproject.toml
├── src/arm_nih_reports/       կատալոգ, ներբեռնում, OCR, PDF, նորմալացում, թարգմանություն, կառուցում
├── sql/                      սխեմա, տեսքեր և որակ
├── scripts/                  եռալեզու նոթբուքերի ստեղծում և գործարկում
├── data/
│   ├── catalog/              աղբյուրների մանիֆեստներ
│   ├── raw/                  բնօրինակ HTML և PDF
│   ├── translations/         թարգմանության հիշողություն և overrides
│   ├── ocr/, extract/        ածանցյալ քեշեր, git-ում անտեսված
│   └── arm_nih_reports.duckdb
└── docs/
    ├── en/, hy/, ru/         ուղեցույցներ, ցանկեր, որակ և նոթբուքեր
    └── data_dictionary.md    աղյուսակների և դաշտերի ավտոմատ բառարան
```

## Թարգմանության ընթացիկ վիճակ

**Այս հավաքածուում ամբողջական մեքենական թարգմանությունը ավարտված չէ։** 22 390 պարտադիր տողերից անգլերենը հասանելի է 6 926 հայերեն բնօրինակի, ռուսերենը՝ 26-ի համար. հայերենը հասանելի է 1 221 անգլերեն բնօրինակի, ռուսերենը՝ 18-ի համար։ Պահված են 6 686 պաշտոնական երկլեզու զույգ և 53 ձեռքի բառապաշարային գրառում։ Հանրային Google-ը վերադարձնում է HTTP 429, OpenAI-ը հայտնում է `credit_balance_exhausted`, իսկ Google Cloud-ը պահանջում է OAuth credentials, որոնք դեռ կարգավորված չեն։ Ուստի `make qc`-ը չի անցնում պարտադիր `translation_completeness` ստուգումը։ Անհրաժեշտության դեպքում նոթբուքերում ցուցադրվում է բնօրինակ պիտակը որպես տեսանելի fallback։

Google OAuth-ը (Application Default Credentials կամ `GOOGLE_ACCESS_TOKEN`) կարգավորելուց հետո շարունակեք.

```bash
make translate PROVIDER=googlecloud
make build && make docs && make notebook && make qc
```

## Կարևոր սահմանափակումներ

- Որոշ «English» հղումներ պարունակում են հայերեն կամ նույն PDF-ը. դրա համար պահվում են `source_lang` և `detected_lang`։
- 2017 և 2018 թվականների հայերեն տարեգրքերը սկաներ են։ OCR տեքստն ու վստահությունն պահվում են. հիմնական դիտարկումները կարող են գալ անգլերեն տեքստային տարբերակից։
- Օգտագործվում են վեկտորային ցանցեր, տեքստի երկրաչափություն և պտտման նորմալացում։ Գծապատկերների և անորոշ թվերի տոքենները մնում են ստուգելի։
- `topic`-ը ենթադրված նավիգացիոն խումբ է. աղբյուրի անվանումն ու միավորը հիմնական են։
- Կոդի լիցենզիա ընտրված չէ. փաստաթղթերի իրավունքները պատկանում են ԱԱԻ-ին և հրատարակիչներին։

Փաստաթղթեր՝ [աղբյուրներ](docs/hy/sources.md) · [հրապարակումներ](docs/hy/documents.md) · [ֆայլեր](docs/hy/inventory.md) · [բազա](docs/hy/database.md) · [որակ](docs/hy/data_quality.md) · [սպասարկում](docs/hy/maintenance.md)։
