from __future__ import annotations

import argparse
import time
import tracemalloc
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path

import duckdb
import pandas as pd

from stream_processor import aggregate_with_generator


@dataclass
class EngineResult:
    name: str
    elapsed_sec: float
    peak_memory_mb: float
    totals: dict[tuple[str, str], float]


def run_generator(csv_path: Path) -> EngineResult:
    summary = aggregate_with_generator(csv_path)
    return EngineResult(
        name="Python Generator",
        elapsed_sec=summary.elapsed_sec,
        peak_memory_mb=summary.peak_memory_kb / 1024,
        totals=summary.totals,
    )


def run_pandas_chunks(csv_path: Path, chunk_size: int = 100_000) -> EngineResult:
    totals: dict[tuple[str, str], float] = defaultdict(float)

    tracemalloc.start()
    t0 = time.perf_counter()

    reader = pd.read_csv(
        csv_path,
        usecols=["category", "store", "amount"],
        dtype={"category": "string", "store": "string", "amount": "string"},
        chunksize=chunk_size,
    )
    for chunk in reader:
        chunk["amount"] = (
            chunk["amount"].str.replace(",", ".", regex=False).astype("float64")
        )
        grouped = chunk.groupby(["category", "store"], observed=True)["amount"].sum()
        for key, value in grouped.items():
            totals[(str(key[0]), str(key[1]))] += float(value)

    elapsed_sec = time.perf_counter() - t0
    _, peak_bytes = tracemalloc.get_traced_memory()
    tracemalloc.stop()

    return EngineResult(
        name=f"Pandas (chunk={chunk_size:,})",
        elapsed_sec=elapsed_sec,
        peak_memory_mb=peak_bytes / (1024 * 1024),
        totals=dict(totals),
    )


def run_duckdb(csv_path: Path) -> EngineResult:
    posix_path = csv_path.as_posix()
    query = f"""
        SELECT
            category,
            store,
            SUM(CAST(REPLACE(amount, ',', '.') AS DOUBLE)) AS total_amount
        FROM read_csv('{posix_path}', header=true, types={{'amount': 'VARCHAR'}})
        GROUP BY category, store
    """

    tracemalloc.start()
    t0 = time.perf_counter()

    rows = duckdb.sql(query).fetchall()
    totals = {(str(cat), str(store)): float(val) for cat, store, val in rows}

    elapsed_sec = time.perf_counter() - t0
    _, peak_bytes = tracemalloc.get_traced_memory()
    tracemalloc.stop()

    return EngineResult(
        name="DuckDB SQL",
        elapsed_sec=elapsed_sec,
        peak_memory_mb=peak_bytes / (1024 * 1024),
        totals=totals,
    )


def print_comparison(results: list[EngineResult]) -> None:
    print("\nÜç Üsulun Müqayisəsi:")
    header = f"{'Üsul':<26} | {'Müddət (s)':>10} | {'Peak RAM (MiB)':>15} | {'Ümumi məbləğ':>16}"
    print(header)
    print("-" * len(header))
    for res in results:
        grand_total = sum(res.totals.values())
        print(
            f"{res.name:<26} | {res.elapsed_sec:>10.4f} | "
            f"{res.peak_memory_mb:>15.4f} | {grand_total:>16,.2f}"
        )


def verify_consistency(results: list[EngineResult]) -> None:
    base = results[0]
    print("\nNəticələrin Uyğunluq Yoxlaması (baza: Python Generator):")
    for other in results[1:]:
        same_keys = set(base.totals.keys()) == set(other.totals.keys())
        max_diff = max(
            abs(base.totals[k] - other.totals[k]) for k in base.totals.keys()
        )
        rounded_match = all(
            round(base.totals[k], 2) == round(other.totals[k], 2)
            for k in base.totals.keys()
        )
        print(
            f"  - vs {other.name:<24}: açarlar eyni={same_keys}, "
            f"maks float fərqi={max_diff:.2e}, 2 onluqda eyni={rounded_match}"
        )


def compare_type_inference(csv_path: Path) -> None:
    posix_path = csv_path.as_posix()
    print("\nTip Təxmini Müqayisəsi (DuckDB DESCRIBE vs Pandas dtypes):")
    duck_desc = duckdb.sql(f"DESCRIBE SELECT * FROM '{posix_path}'").fetchall()
    pandas_dtypes = pd.read_csv(csv_path, low_memory=False).dtypes

    print(f"{'Sütun':<12} | {'DuckDB':<14} | {'Pandas'}")
    print("-" * 44)
    for col_name, col_type, *_ in duck_desc:
        print(f"{col_name:<12} | {col_type:<14} | {pandas_dtypes[col_name]}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Generator, Pandas və DuckDB müqayisəsi")
    parser.add_argument(
        "--input",
        type=Path,
        default=Path("data/sales_2026201122.csv"),
    )
    parser.add_argument("--chunk-size", type=int, default=100_000)
    args = parser.parse_args()

    results = [
        run_generator(args.input),
        run_pandas_chunks(args.input, chunk_size=args.chunk_size),
        run_duckdb(args.input),
    ]
    print_comparison(results)
    verify_consistency(results)
    compare_type_inference(args.input)


if __name__ == "__main__":
    main()