"""Day 1 - write typed, sorted copies of the 10 raw CSVs to data/processed/.

Raw files are never modified. No values are changed or dropped: only types are fixed
(dates parsed, amfi_code as int), strings stripped, rows sorted by natural key.
Anomalies (see reports/day1_data_quality_summary.md) are intentionally KEPT.
Run: python build_processed.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from data_ingestion import load_all

OUT = Path(__file__).parent / "data" / "processed"
SORT = {
    "nav_history": ["amfi_code", "date"],
    "benchmark_indices": ["index_name", "date"],
    "investor_transactions": ["transaction_date", "investor_id"],
    "monthly_sip_inflows": ["month"],
    "industry_folio_count": ["month"],
    "category_inflows": ["month", "category"],
    "aum_by_fund_house": ["date", "fund_house"],
}

if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    for name, df in load_all().items():
        for c in df.select_dtypes(include=["object", "string"]).columns:
            df[c] = df[c].str.strip()
        if name in SORT:
            df = df.sort_values(SORT[name]).reset_index(drop=True)
        df.to_csv(OUT / f"{name}.csv", index=False)
        print(f"{name}: {df.shape} -> data/processed/{name}.csv")
