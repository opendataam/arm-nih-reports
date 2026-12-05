import argparse
import logging


def main() -> None:
    parser = argparse.ArgumentParser(prog="arm-nih-reports")
    parser.add_argument("--verbose", action="store_true")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("catalog", help="collect publication pages and file manifests")
    commands.add_parser("fetch", help="download and checksum all catalogued PDF files")
    for name, help_text in (("ocr", "OCR pages without an embedded text layer"),
                            ("extract", "extract pages, numeric tokens and tables from local PDF files")):
        command = commands.add_parser(name, help=help_text)
        command.add_argument("--file", action="append", default=[], help="process only this file ID; repeatable")
        command.add_argument("--workers", type=int, default=1 if name == "extract" else 2)
        command.add_argument("--force", action="store_true", help="ignore the checksum-matched local cache")
    commands.add_parser("build", help="atomically rebuild the DuckDB database from local extraction files")
    commands.add_parser("align", help="align official Armenian and English tables using numeric signatures")
    translation = commands.add_parser("translate", help="fill the persistent hy/en/ru translation memory")
    translation.add_argument("--offline", action="store_true", help="only update the translation manifest")
    translation.add_argument("--provider", choices=["google", "googlecloud", "openai"], default="google")
    commands.add_parser("docs", help="generate inventories and data documentation from DuckDB")
    commands.add_parser("snapshot", help="export verified Parquet, compressed DuckDB and source archives")
    commands.add_parser("decompress", help="restore DuckDB from the compressed snapshot")
    commands.add_parser("qc", help="print database quality checks")
    args = parser.parse_args()
    logging.basicConfig(level=logging.DEBUG if args.verbose else logging.INFO, format="%(levelname)s %(message)s")
    if args.command == "catalog":
        from .catalog import crawl
        crawl()
    elif args.command == "fetch":
        from .fetch import fetch
        fetch()
    elif args.command == "ocr":
        from .ocr import run
        run(args.file, args.workers, args.force)
    elif args.command == "extract":
        from .extract import run
        run(args.file, args.workers, args.force)
    elif args.command == "build":
        from .build import build
        build()
    elif args.command == "align":
        from .align import align
        align()
    elif args.command == "translate":
        from .translations import translate
        translate(args.offline, args.provider)
    elif args.command == "docs":
        from .docs import generate
        generate()
    elif args.command == "snapshot":
        from .snapshot import create_snapshot
        create_snapshot()
    elif args.command == "decompress":
        from .snapshot import decompress_database
        decompress_database()
    elif args.command == "qc":
        from .build import print_qc
        print_qc()
