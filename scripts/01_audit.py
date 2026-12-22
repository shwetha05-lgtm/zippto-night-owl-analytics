import json
from pathlib import Path
import pandas as pd

DATA_DIR = Path("data")
LOG_PATH = Path("logs/audit_summary.md")
LOG_PATH.parent.mkdir(parents=True, exist_ok=True)

report = ["# Day 1 Raw Data Audit Summary\n"]

def load_csv(name):
    path = DATA_DIR / name
    if not path.exists():
        report.append(f"- **MISSING:** `{name}`\n")
        return None
    df = pd.read_csv(path, low_memory=False)
    report.append(f"## `{name}`")
    report.append(f"- Rows: `{len(df):,}` | Columns: `{len(df.columns)}`")
    report.append(f"- Columns: `{list(df.columns)}`")
    nulls = df.isna().sum()
    nulls = nulls[nulls > 0]
    if len(nulls) > 0:
        report.append(f"- Null counts: `{nulls.to_dict()}`")
    else:
        report.append("- Null counts: None")
    report.append("")
    return df

orders = load_csv("orders.csv")
customers = load_csv("customers.csv")
exp = load_csv("experiment_assignment.csv")
riders = load_csv("riders.csv")
stores = load_csv("stores.csv")
cost_rider = load_csv("cost_rider_by_hour.csv")

cost_sheet_path = DATA_DIR / "cost_sheet.json"
if cost_sheet_path.exists():
    with open(cost_sheet_path, "r", encoding="utf-8") as f:
        cost_sheet = json.load(f)
    report.append("## `cost_sheet.json`")
    report.append(f"```json\n{json.dumps(cost_sheet, indent=2)}\n```\n")
else:
    report.append("- **MISSING:** `cost_sheet.json`\n")

if orders is not None:
    report.append("## Orders Deep Checks")
    report.append(f"- Exact duplicate rows: `{orders.duplicated().sum():,}`")
    if "order_id" in orders.columns:
        report.append(f"- Duplicate `order_id` rows: `{orders.duplicated(subset=['order_id'], keep=False).sum():,}`")
    if "source_system" in orders.columns:
        report.append(f"- `source_system` counts: `{orders['source_system'].value_counts(dropna=False).to_dict()}`")
    if "is_test" in orders.columns:
        report.append(f"- `is_test` counts: `{orders['is_test'].value_counts(dropna=False).to_dict()}`")
    if "status" in orders.columns:
        report.append(f"- `status` counts: `{orders['status'].value_counts(dropna=False).to_dict()}`")
    if "city" in orders.columns:
        report.append(f"- Unique `city` variants ({orders['city'].nunique()}): `{sorted(orders['city'].dropna().astype(str).unique().tolist())}`")

    ts_col = next((c for c in ["order_timestamp", "created_at", "order_time"] if c in orders.columns), None)
    if ts_col:
        raw_ts = orders[ts_col].astype(str)
        utc_mask = raw_ts.str.endswith("Z")
        report.append(f"- Timestamp column `{ts_col}` UTC (`Z` suffix) rows: `{utc_mask.sum():,}`")
        parsed_ist = pd.to_datetime(raw_ts, utc=True, errors="coerce").dt.tz_convert("Asia/Kolkata")
        launch_dates = parsed_ist[parsed_ist >= "2026-09-28"].dt.date
        report.append(f"- Min IST date: `{parsed_ist.min()}` | Max IST date: `{parsed_ist.max()}`")
        report.append(f"- Distinct dates >= 2026-09-28: `{launch_dates.nunique()}`")

    report.append("\n## Join Integrity Checks")
    for col, ref_df, ref_col, label in [
        ("customer_id", customers, "customer_id", "customers"),
        ("store_id", stores, "store_id", "stores"),
        ("rider_id", riders, "rider_id", "riders"),
        ("customer_id", exp, "customer_id", "experiment_assignment"),
    ]:
        if ref_df is not None and col in orders.columns and ref_col in ref_df.columns:
            orphans = (~orders[col].isin(ref_df[ref_col])).sum()
            report.append(f"- Orders `{col}` not in `{label}`: `{orphans:,}`")

LOG_PATH.write_text("\n".join(report), encoding="utf-8")
print(f"Audit complete! Saved to {LOG_PATH}")