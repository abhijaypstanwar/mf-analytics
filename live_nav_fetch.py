"""Day 1 - fetch live NAV history from mfapi.in and save raw CSVs.

Usage:  python live_nav_fetch.py
Assumptions: needs internet access to https://api.mfapi.in ; 1 request/scheme with retry.
Output: data/raw/live_nav_<code>.csv (date, nav) + data/raw/live_nav_<code>_meta.json
Sample test inputs built in: SCHEMES dict below (HDFC Top 100 Direct + 5 key schemes).
"""
import json
import time
from pathlib import Path

import pandas as pd
import requests

BASE = "https://api.mfapi.in/mf"
RAW = Path(__file__).parent / "data" / "raw"
RAW.mkdir(parents=True, exist_ok=True)

PRIMARY = {125497: "HDFC Top 100 Direct"}
KEY_SCHEMES = {
    119551: "SBI Bluechip",
    120503: "ICICI Bluechip",
    118632: "Nippon Large Cap",
    119092: "Axis Bluechip",
    120841: "Kotak Bluechip",
}


def fetch_nav(code, retries=3, timeout=30):
    url = f"{BASE}/{code}"
    for attempt in range(1, retries + 1):
        try:
            r = requests.get(url, timeout=timeout)
            r.raise_for_status()
            payload = r.json()
            if payload.get("status") == "ERROR" or not payload.get("data"):
                raise ValueError(f"empty/error payload for {code}: {str(payload)[:200]}")
            return payload
        except (requests.RequestException, ValueError) as e:
            print(f"  attempt {attempt}/{retries} failed for {code}: {e}")
            time.sleep(2 * attempt)
    raise RuntimeError(f"could not fetch {code}")


def to_frame(payload):
    df = pd.DataFrame(payload["data"])               # columns: date (dd-mm-yyyy), nav (str)
    df["date"] = pd.to_datetime(df["date"], format="%d-%m-%Y")
    df["nav"] = pd.to_numeric(df["nav"], errors="coerce")
    return df.sort_values("date").reset_index(drop=True)


def save(code, label):
    payload = fetch_nav(code)
    df = to_frame(payload)
    df.insert(0, "amfi_code", code)
    out = RAW / f"live_nav_{code}.csv"
    df.to_csv(out, index=False)
    (RAW / f"live_nav_{code}_meta.json").write_text(json.dumps(payload["meta"], indent=2))
    print(f"{code} {label}: {len(df)} rows {df.date.min().date()} -> {df.date.max().date()} "
          f"latest NAV {df.nav.iloc[-1]} | nulls={df.nav.isna().sum()} | saved {out.name}")
    print("  meta:", payload["meta"])
    return df


def run(schemes):
    """Fetch each scheme independently; one failure never stops the rest."""
    ok, failed, frames = [], {}, []
    for c, l in schemes.items():
        try:
            frames.append(save(c, l))
            ok.append(c)
        except Exception as e:  # noqa: BLE001 - log and continue
            failed[c] = str(e)
            print(f"  SKIPPED {c} {l}: {e}")
        time.sleep(1)  # be polite to the free API
    return ok, failed, frames


if __name__ == "__main__":
    ok, failed, frames = run({**PRIMARY, **KEY_SCHEMES})
    if frames:
        allnav = pd.concat(frames)
        allnav.to_csv(RAW / "live_nav_all_fetched.csv", index=False)
        print(f"\nCombined: {len(allnav)} rows -> data/raw/live_nav_all_fetched.csv")
    print(f"\nSUMMARY: {len(ok)} ok {ok} | {len(failed)} failed {list(failed)}")
    raise SystemExit(1 if failed else 0)
