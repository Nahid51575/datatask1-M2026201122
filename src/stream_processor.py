from __future__ import annotations

import argparse
import csv
import time
import tracemalloc
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path
from typing import Iterator
@dataclass
class StreamSummary:
    total_rows: int
    fixed_comma_rows: int
    fixed_comma_total: float
    unparseable_rows: int
    totals: dict[tuple[str, str], float]
    elapsed_sec: float
    peak_memory_kb: float


def iter_sales_records(csv_path: Path) -> Iterator[tuple[str, str, str]]:
    """CSV faylını RAM-a yükləmədən sətir-sətir (generator ilə) oxuyur."""
    with csv_path.open("r", encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        for row in reader:
            yield row["category"], row["store"], row["amount"]


def parse_amount(raw_value: str) -> tuple[float, bool]:
    """Məbləği float-a çevirir; vergüllü onluq olarsa düzəldib True qaytarır."""
    try:
        return float(raw_value), False
    except ValueError:
        if "," in raw_value:
            return float(raw_value.replace(",", ".")), True
        raise


def aggregate_with_generator(csv_path: Path) -> StreamSummary:
    totals: dict[tuple[str, str], float] = defaultdict(float)
    total_rows = 0
    fixed_comma_rows = 0
    fixed_comma_total = 0.0
    unparseable_rows = 0

    tracemalloc.start()
    start_time = time.perf_counter()

    for category, store, raw_amount in iter_sales_records(csv_path):
        total_rows += 1
        try:
            amount, was_fixed = parse_amount(raw_amount)
        except ValueError:
            unparseable_rows += 1
            continue

        if was_fixed:
            fixed_comma_rows += 1
            fixed_comma_total += amount

        totals[(category, store)] += amount

    elapsed_sec = time.perf_counter() - start_time
    _, peak_bytes = tracemalloc.get_traced_memory()
    tracemalloc.stop()

    return StreamSummary(
        total_rows=total_rows,
        fixed_comma_rows=fixed_comma_rows,
        fixed_comma_total=fixed_comma_total,
        unparseable_rows=unparseable_rows,
        totals=dict(totals),
        elapsed_sec=elapsed_sec,
        peak_memory_kb=peak_bytes / 1024,
    )


def print_summary(summary: StreamSummary) -> None:
    grand_total = sum(summary.totals.values())
    impact_pct = (summary.fixed_comma_total / grand_total * 100) if grand_total else 0.0

    print(f"Ümumi oxunan sətir sayı : {summary.total_rows:,}")
    print(f"Vergüllü (düzəldilən)   : {summary.fixed_comma_rows:,} sətir")
    print(f"Düzəldilən məbləğ cəmi  : {summary.fixed_comma_total:,.2f} ({impact_pct:.4f}%)")
    print(f"Oxuna bilməyən sətir    : {summary.unparseable_rows:,}")
    print(f"Ümumi məbləğ (hamısı)   : {grand_total:,.2f}")
    print(f"İcra müddəti            : {summary.elapsed_sec:.4f} san")
    print(f"Maksimum yaddaş (peak)  : {summary.peak_memory_kb:.2f} KiB ({summary.peak_memory_kb / 1024:.4f} MiB)")
    print("\nKateqoriya × Mağaza üzrə cəm:")
    print(f"{'Kateqoriya':<14} | {'Mağaza':<18} | {'Ümumi məbləğ':>14}")
    print("-" * 52)
    for (category, store), amount in sorted(summary.totals.items()):
        print(f"{category:<14} | {store:<18} | {amount:>14,.2f}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Generator ilə CSV aqreqasiyası")
    parser.add_argument(
        "--input",
        type=Path,
        default=Path("data/sales_2026201122.csv"),
        help="CSV faylının yolu",
    )
    args = parser.parse_args()
    summary = aggregate_with_generator(args.input)
    print_summary(summary)


if __name__ == "__main__":
    main()