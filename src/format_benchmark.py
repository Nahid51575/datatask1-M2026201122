from __future__ import annotations

import argparse
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

import pandas as pd
import pyarrow.parquet as pq


@dataclass
class FormatMetrics:
    name: str
    size_mb: float
    write_sec: float | None
    read_full_sec: float
    read_amount_sec: float


def measure_avg(action: Callable[[], object], runs: int = 3) -> float:
    durations: list[float] = []
    for _ in range(runs):
        t0 = time.perf_counter()
        action()
        durations.append(time.perf_counter() - t0)
    return sum(durations) / len(durations)


def load_clean_frame(csv_path: Path) -> pd.DataFrame:
    df = pd.read_csv(
        csv_path,
        dtype={
            "id": "int64",
            "category": "string",
            "store": "string",
            "amount": "string",
            "sold_at": "string",
        },
    )
    df["amount"] = df["amount"].str.replace(",", ".", regex=False).astype("float64")
    return df


def file_size_mb(path: Path) -> float:
    return path.stat().st_size / (1024 * 1024)


def run_benchmarks(csv_path: Path, out_dir: Path, runs: int = 3) -> list[FormatMetrics]:
    print("CSV faylı yüklənir və amount sütunu təmizlənir...")
    df = load_clean_frame(csv_path)
    stem = csv_path.stem

    jsonl_path = out_dir / f"{stem}.jsonl"
    snappy_path = out_dir / f"{stem}_snappy.parquet"
    zstd_path = out_dir / f"{stem}_zstd.parquet"

    results: list[FormatMetrics] = []

    print("1/4 CSV oxunma ölçülür...")
    results.append(
        FormatMetrics(
            name="CSV (orijinal)",
            size_mb=file_size_mb(csv_path),
            write_sec=None,
            read_full_sec=measure_avg(lambda: pd.read_csv(csv_path), runs),
            read_amount_sec=measure_avg(
                lambda: pd.read_csv(csv_path, usecols=["amount"]), runs
            ),
        )
    )

    print("2/4 JSON Lines ölçülür...")
    jsonl_write = measure_avg(
        lambda: df.to_json(jsonl_path, orient="records", lines=True, force_ascii=False),
        runs,
    )
    results.append(
        FormatMetrics(
            name="JSON Lines",
            size_mb=file_size_mb(jsonl_path),
            write_sec=jsonl_write,
            read_full_sec=measure_avg(lambda: pd.read_json(jsonl_path, lines=True), runs),
            read_amount_sec=measure_avg(
                lambda: pd.read_json(jsonl_path, lines=True)["amount"], runs
            ),
        )
    )

    print("3/4 Parquet (snappy) ölçülür...")
    snappy_write = measure_avg(
        lambda: df.to_parquet(
            snappy_path, engine="pyarrow", compression="snappy", index=False
        ),
        runs,
    )
    results.append(
        FormatMetrics(
            name="Parquet (snappy)",
            size_mb=file_size_mb(snappy_path),
            write_sec=snappy_write,
            read_full_sec=measure_avg(
                lambda: pd.read_parquet(snappy_path, engine="pyarrow"), runs
            ),
            read_amount_sec=measure_avg(
                lambda: pd.read_parquet(
                    snappy_path, engine="pyarrow", columns=["amount"]
                ),
                runs,
            ),
        )
    )

    print("4/4 Parquet (zstd) ölçülür...")
    zstd_write = measure_avg(
        lambda: df.to_parquet(
            zstd_path, engine="pyarrow", compression="zstd", index=False
        ),
        runs,
    )
    results.append(
        FormatMetrics(
            name="Parquet (zstd)",
            size_mb=file_size_mb(zstd_path),
            write_sec=zstd_write,
            read_full_sec=measure_avg(
                lambda: pd.read_parquet(zstd_path, engine="pyarrow"), runs
            ),
            read_amount_sec=measure_avg(
                lambda: pd.read_parquet(
                    zstd_path, engine="pyarrow", columns=["amount"]
                ),
                runs,
            ),
        )
    )

    return results


def print_table(results: list[FormatMetrics], runs: int) -> None:
    print(f"\nFormat Müqayisəsi ({runs} ölçmənin ortası):")
    header = (
        f"{'Format':<18} | {'Ölçü (MB)':>10} | {'Yazma (s)':>10} | "
        f"{'Tam oxu (s)':>12} | {'Yalnız amount (s)':>18}"
    )
    print(header)
    print("-" * len(header))
    for item in results:
        w_str = f"{item.write_sec:.4f}" if item.write_sec is not None else "-"
        print(
            f"{item.name:<18} | {item.size_mb:>10.2f} | {w_str:>10} | "
            f"{item.read_full_sec:>12.4f} | {item.read_amount_sec:>18.4f}"
        )


def inspect_parquet_metadata(parquet_path: Path) -> None:
    meta = pq.ParquetFile(parquet_path).metadata
    print(f"\nParquet Metadata ({parquet_path.name}):")
    print(
        f"Sətir sayı: {meta.num_rows:,} | Row group sayı: {meta.num_row_groups} | "
        f"Sütun sayı: {meta.num_columns}"
    )
    rg = meta.row_group(0)
    for idx in range(rg.num_columns):
        col = rg.column(idx)
        if col.is_stats_set:
            stats = f"min={col.statistics.min}, max={col.statistics.max}"
        else:
            stats = "statistika yoxdur"
        print(f"  - {col.path_in_schema:<10} | codec={col.compression:<6} | {stats}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Fayl formatlarının benchmarkı")
    parser.add_argument(
        "--input",
        type=Path,
        default=Path("data/sales_2026201122.csv"),
    )
    parser.add_argument("--out-dir", type=Path, default=Path("data"))
    parser.add_argument("--runs", type=int, default=3)
    args = parser.parse_args()

    results = run_benchmarks(args.input, args.out_dir, runs=args.runs)
    print_table(results, runs=args.runs)
    inspect_parquet_metadata(args.out_dir / f"{args.input.stem}_zstd.parquet")


if __name__ == "__main__":
    main()