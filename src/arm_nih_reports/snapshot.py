import hashlib
import logging
import shutil
import subprocess
import zipfile
from pathlib import Path

import duckdb

from . import config
from .utils import read_json, sha256_file, utc_now, write_json

log = logging.getLogger(__name__)
ZSTD_LEVEL = 19


def zstd_executable() -> str:
    executable = shutil.which("zstd")
    if not executable:
        raise RuntimeError("zstd is required (for example: brew install zstd or apt install zstd)")
    return executable


def identifier(name: str) -> str:
    return '"' + name.replace('"', '""') + '"'


def literal(value: str) -> str:
    return "'" + value.replace("'", "''") + "'"


def objects(connection) -> list[tuple[str, str]]:
    return connection.execute("""
        SELECT table_name AS name, 'table' AS kind FROM duckdb_tables() WHERE schema_name = 'main'
        UNION ALL SELECT view_name, 'view' FROM duckdb_views() WHERE schema_name = 'main' AND NOT internal
        ORDER BY kind, name
    """).fetchall()


def verify_parquet(connection, name: str, path: Path) -> int:
    source = identifier(name)
    parquet = f"read_parquet({literal(str(path))})"
    left = connection.execute(f"SELECT count(*) FROM (SELECT * FROM {source} EXCEPT ALL SELECT * FROM {parquet})").fetchone()[0]
    right = connection.execute(f"SELECT count(*) FROM (SELECT * FROM {parquet} EXCEPT ALL SELECT * FROM {source})").fetchone()[0]
    if left or right:
        raise ValueError(f"Parquet content differs for {name}: {left} missing, {right} extra")
    return connection.execute(f"SELECT count(*) FROM {source}").fetchone()[0]


def export_parquet(connection, destination: Path) -> list[dict]:
    records = []
    for name, kind in objects(connection):
        path = destination / f"{name}.parquet"
        connection.execute(f"COPY (SELECT * FROM {identifier(name)}) TO {literal(str(path))} "
                           "(FORMAT PARQUET, COMPRESSION ZSTD, ROW_GROUP_SIZE 100000)")
        rows = verify_parquet(connection, name, path)
        columns = [{"name": column, "type": data_type} for column, data_type, *_ in
                   connection.execute(f"DESCRIBE {identifier(name)}").fetchall()]
        records.append({"name": name, "kind": kind, "file": path.name, "rows": rows, "columns": columns,
                        "size_bytes": path.stat().st_size, "sha256": sha256_file(path), "verified": True})
        log.info("Parquet %-32s %10d rows, %10d bytes", name, rows, path.stat().st_size)
    return records


def compress_database(source: Path, destination: Path) -> dict:
    temporary = destination.with_name(destination.name + ".tmp")
    temporary.unlink(missing_ok=True)
    with temporary.open("wb") as stream:
        subprocess.run([zstd_executable(), f"-{ZSTD_LEVEL}", "-q", "--stdout", str(source)], stdout=stream, check=True)
    process = subprocess.Popen([zstd_executable(), "-d", "-q", "--stdout", str(temporary)], stdout=subprocess.PIPE)
    digest = hashlib.sha256()
    for block in iter(lambda: process.stdout.read(1024 * 1024), b""):
        digest.update(block)
    if process.wait() != 0:
        raise RuntimeError("zstd failed while verifying the compressed database")
    if digest.hexdigest() != sha256_file(source):
        raise ValueError("Decompressed DuckDB does not match the source")
    temporary.replace(destination)
    return {"file": destination.name, "compression": "ZStandard", "level": ZSTD_LEVEL,
            "size_bytes": destination.stat().st_size, "sha256": sha256_file(destination)}


def replace_directory(building: Path, destination: Path) -> None:
    previous = destination.with_name(destination.name + ".previous")
    if previous.exists():
        shutil.rmtree(previous)
    if destination.exists():
        destination.replace(previous)
    building.replace(destination)
    if previous.exists():
        shutil.rmtree(previous)


def package_parquet(expected_files: int) -> dict:
    config.RELEASE_DIR.mkdir(parents=True, exist_ok=True)
    temporary = config.PARQUET_ZIP_PATH.with_name(config.PARQUET_ZIP_PATH.name + ".tmp")
    temporary.unlink(missing_ok=True)
    with zipfile.ZipFile(temporary, "w", compression=zipfile.ZIP_STORED) as archive:
        for path in sorted(config.PARQUET_DIR.iterdir()):
            if path.suffix == ".parquet" or path.name == "manifest.json":
                archive.write(path, f"parquet/{path.name}")
    with zipfile.ZipFile(temporary) as archive:
        if archive.testzip() is not None or len(archive.namelist()) != expected_files + 1:
            raise ValueError("Parquet ZIP validation failed")
    temporary.replace(config.PARQUET_ZIP_PATH)
    return {"file": config.PARQUET_ZIP_PATH.name, "size_bytes": config.PARQUET_ZIP_PATH.stat().st_size,
            "sha256": sha256_file(config.PARQUET_ZIP_PATH)}


def package_raw() -> dict:
    config.RELEASE_DIR.mkdir(parents=True, exist_ok=True)
    paths = sorted(path for base in (config.RAW_DIR, config.CATALOG_DIR) for path in base.rglob("*") if path.is_file())
    if not paths:
        raise FileNotFoundError("Raw source files are missing; run make catalog and make fetch first")
    temporary = config.RAW_ZIP_PATH.with_name(config.RAW_ZIP_PATH.name + ".tmp")
    temporary.unlink(missing_ok=True)
    with zipfile.ZipFile(temporary, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for path in paths:
            compression = zipfile.ZIP_STORED if path.suffix == ".pdf" else zipfile.ZIP_DEFLATED
            archive.write(path, f"data/{path.relative_to(config.DATA_DIR)}", compress_type=compression)
    with zipfile.ZipFile(temporary) as archive:
        if archive.testzip() is not None or len(archive.namelist()) != len(paths):
            raise ValueError("Raw source ZIP validation failed")
    temporary.replace(config.RAW_ZIP_PATH)
    return {"file": config.RAW_ZIP_PATH.name, "size_bytes": config.RAW_ZIP_PATH.stat().st_size,
            "sha256": sha256_file(config.RAW_ZIP_PATH), "files": len(paths)}


def write_checksums() -> None:
    paths = [config.ZSTD_PATH, config.PARQUET_ZIP_PATH, config.RAW_ZIP_PATH]
    content = "".join(f"{sha256_file(path)}  {path.name}\n" for path in paths)
    (config.RELEASE_DIR / "SHA256SUMS").write_text(content, encoding="utf-8")


def create_snapshot() -> dict:
    source = config.DUCKDB_PATH
    if not source.exists():
        raise FileNotFoundError("Build the DuckDB database first")
    building = config.PARQUET_DIR.with_name(config.PARQUET_DIR.name + ".building")
    if building.exists():
        shutil.rmtree(building)
    building.mkdir(parents=True)
    connection = duckdb.connect(str(source), read_only=True)
    try:
        records = export_parquet(connection, building)
    finally:
        connection.close()
    database_hash = sha256_file(source)
    compressed_path = config.ZSTD_PATH.with_name(config.ZSTD_PATH.name + ".building")
    compressed = compress_database(source, compressed_path)
    compressed["file"] = config.ZSTD_PATH.name
    manifest = {
        "format_version": 1, "created_at": utc_now(),
        "source_database": {"file": source.name, "size_bytes": source.stat().st_size, "sha256": database_hash},
        "compressed_database": compressed, "parquet_compression": "ZStandard",
        "verification": "Exact two-way EXCEPT ALL comparison for every table and view",
        "compression_ratio": round(source.stat().st_size / compressed["size_bytes"], 3), "objects": records,
    }
    write_json(building / "manifest.json", manifest)
    replace_directory(building, config.PARQUET_DIR)
    compressed_path.replace(config.ZSTD_PATH)
    package = package_parquet(len(records))
    raw_package = package_raw()
    write_checksums()
    log.info("Parquet ZIP: %s (%d bytes)", config.PARQUET_ZIP_PATH, package["size_bytes"])
    log.info("Raw ZIP: %s (%d bytes)", config.RAW_ZIP_PATH, raw_package["size_bytes"])
    log.info("Snapshot complete: %d objects; DuckDB %d -> %d bytes (%.2fx)", len(records), source.stat().st_size,
             compressed["size_bytes"], manifest["compression_ratio"])
    return manifest


def decompress_database() -> None:
    source = config.ZSTD_PATH
    destination = config.DUCKDB_PATH
    if not source.exists():
        raise FileNotFoundError(f"Compressed database not found: {source}; run make snapshot first")
    if destination.exists():
        raise FileExistsError(f"Refusing to overwrite {destination}; run make clean first")
    temporary = destination.with_name(destination.stem + ".decompressing" + destination.suffix)
    temporary.unlink(missing_ok=True)
    with temporary.open("wb") as stream:
        subprocess.run([zstd_executable(), "-d", "-q", "--stdout", str(source)], stdout=stream, check=True)
    manifest = read_json(config.PARQUET_DIR / "manifest.json", {})
    expected = manifest.get("source_database", {}).get("sha256")
    if expected and sha256_file(temporary) != expected:
        temporary.unlink(missing_ok=True)
        raise ValueError("Restored DuckDB checksum does not match the snapshot manifest")
    temporary.replace(destination)
    log.info("Decompressed %s -> %s", source, destination)
