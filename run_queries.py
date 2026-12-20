"""Day 2 - run every query in sql/queries.sql against bluestock_mf.db.

Run: python run_queries.py
Prints each result and writes reports/day2_query_results.md (first 15 rows per query).
"""
import re
import sqlite3
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent
DB = ROOT / "bluestock_mf.db"
SQL = ROOT / "sql" / "queries.sql"


def split_queries(text):
    """Return [(title, sql)] using the '-- Qn: title' header lines."""
    parts = re.split(r"^-- (Q\d+: .*)$", text, flags=re.M)
    return [(parts[i].strip(), parts[i + 1].strip()) for i in range(1, len(parts), 2)]


def main(max_rows=15):
    con = sqlite3.connect(DB)
    out = ["# Day 2 query results", "", f"Source: `sql/queries.sql` on `{DB.name}`. "
           f"Showing up to {max_rows} rows per query.", ""]
    pd.set_option("display.width", 200, "display.max_columns", 20)
    for title, sql in split_queries(SQL.read_text(encoding="utf-8")):
        df = pd.read_sql_query(sql, con)
        print(f"\n=== {title}  ({len(df)} rows)\n{df.head(max_rows).to_string(index=False)}")
        out += [f"## {title}", "", f"{len(df)} rows.", "", df.head(max_rows).to_markdown(index=False), ""]
    (ROOT / "reports" / "day2_query_results.md").write_text("\n".join(out), encoding="utf-8")
    con.close()


if __name__ == "__main__":
    main()
