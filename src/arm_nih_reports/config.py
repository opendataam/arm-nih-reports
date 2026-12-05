from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = ROOT / "data"
RAW_DIR = DATA_DIR / "raw"
PAGES_DIR = RAW_DIR / "pages"
FILES_DIR = RAW_DIR / "files"
CATALOG_DIR = DATA_DIR / "catalog"
TRANSLATIONS_DIR = DATA_DIR / "translations"
SQL_DIR = ROOT / "sql"
DOCS_DIR = ROOT / "docs"
DUCKDB_PATH = DATA_DIR / "arm_nih_reports.duckdb"
ZSTD_PATH = DATA_DIR / "arm_nih_reports.duckdb.zst"
PARQUET_DIR = DATA_DIR / "parquet"
RELEASE_DIR = DATA_DIR / "release"
PARQUET_ZIP_PATH = RELEASE_DIR / "arm_nih_reports-parquet.zip"
RAW_ZIP_PATH = RELEASE_DIR / "arm_nih_reports-raw.zip"

BASE_URL = "https://nih.am"
SECTION_URL = f"{BASE_URL}/am/subdivisions/health_analytical_center?block=statistical_yearbooks"
LANGS = {"hy": "am", "en": "en"}

USER_AGENT = "arm-nih-reports-collector/0.1 (open data research; python-requests)"
HTTP_TIMEOUT = 120
HTTP_RETRIES = 4
HTTP_DELAY = 0.25
NATIVE_TABLES_DISABLED = {"0120_hy"}
