VENV ?= .venv
PY ?= $(if $(wildcard $(VENV)/bin/python),$(VENV)/bin/python,python3)
UV := $(shell command -v uv 2>/dev/null)
RUN = PYTHONPATH=src $(PY) -m arm_nih_reports
PROVIDER ?= google

.PHONY: help install all catalog fetch ocr extract build align translate docs notebooks-generate notebook lab snapshot decompress qc lint clean

help:
	@echo "make install            create $(VENV) and install the package"
	@echo "make all                catalog -> fetch -> OCR -> extract -> build -> align -> translate -> final build -> docs -> notebooks -> qc"
	@echo "make catalog            collect the NIH publication catalogue"
	@echo "make fetch              download every catalogued source PDF"
	@echo "make ocr                OCR pages without an embedded text layer"
	@echo "make extract            extract local pages, lines, tables and numeric tokens"
	@echo "make build              atomically rebuild data/arm_nih_reports.duckdb from local data"
	@echo "make align              align official Armenian/English tables by numeric signatures"
	@echo "make translate          fill missing English/Russian/Armenian translations"
	@echo "make docs               generate inventories, quality reports and the data dictionary"
	@echo "make notebook           execute docs/{en,hy,ru}/examples.ipynb and save outputs"
	@echo "make notebooks-generate recreate notebooks from shared templates (clears outputs)"
	@echo "make lab                open the English notebook in JupyterLab"
	@echo "make lab LANG=ru        open Russian; LANG=hy opens Armenian; LANG=all opens all three"
	@echo "make snapshot           export verified Parquet, compressed DuckDB and raw ZIP"
	@echo "make decompress         restore DuckDB from the ZStandard snapshot"
	@echo "make qc                 print database quality checks"
	@echo "make lint               run ruff"

install:
ifdef UV
	$(UV) venv --allow-existing --python 3.12 $(VENV)
	$(UV) pip install --python $(VENV)/bin/python -e '.[dev,notebook]'
else
	python3 -m venv $(VENV)
	$(VENV)/bin/python -m pip install -e '.[dev,notebook]'
endif

all: catalog fetch ocr extract build align translate build docs notebook qc

catalog:
	$(RUN) catalog

fetch:
	$(RUN) fetch

ocr:
	$(RUN) ocr --workers 2

extract:
	$(RUN) extract --workers 1

build:
	$(RUN) build

align:
	$(RUN) align

translate:
	$(RUN) translate --provider $(PROVIDER)

docs:
	$(RUN) docs

notebooks-generate:
	$(PY) scripts/generate_notebooks.py

notebook:
	$(PY) scripts/run_notebook.py

NOTEBOOK_LANG := $(if $(filter en hy ru all,$(LANG)),$(LANG),en)
LAB_NOTEBOOKS := $(if $(filter all,$(NOTEBOOK_LANG)),docs/en/examples.ipynb docs/hy/examples.ipynb docs/ru/examples.ipynb,docs/$(NOTEBOOK_LANG)/examples.ipynb)
LAB_PATH := $(if $(filter all,$(NOTEBOOK_LANG)),docs,$(LAB_NOTEBOOKS))
JUPYTER_ARGS ?=
lab:
	$(VENV)/bin/jupyter trust $(LAB_NOTEBOOKS)
	$(VENV)/bin/jupyter lab --config scripts/jupyter_lab_config.py $(JUPYTER_ARGS) $(LAB_PATH)

snapshot:
	$(RUN) snapshot

decompress:
	$(RUN) decompress

qc:
	$(RUN) qc

lint:
	$(PY) -m ruff check src scripts

clean:
	rm -f data/arm_nih_reports.duckdb data/*.building.duckdb data/*.duckdb.wal
