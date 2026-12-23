import json
from pathlib import Path
import numpy as np
import pandas as pd

DATA_DIR = Path("data")
OUT_DIR = Path("data/cleaned")
OUT_DIR.mkdir(parents=True, exist_ok=True)
LOG_PATH = Path("logs/cleaning_summary.md")
LOG_PATH.parent.mkdir(parents=True, exist_ok=True)

CITY_MAP = {
    "blr": "Bengaluru",
    "bangalore": "Bengaluru",
    "bengaluru": "Bengaluru",
    "bombay": "Mumbai",
    "mumbai": "Mumbai",
    "gurgaon": "Gurugram",
    "gurugram": "Gurugram",
    "hyd": "Hyderabad",
    "hyderabad": "Hyderabad",
}

def normalize_city(series: pd.Series) -> pd.Series:
    cleaned = series.astype(str).str.strip().str.lower()
    return cleaned.map(CITY_MAP).fillna(series.astype(str).str.strip().str.title())

orders_raw = pd.read_csv(DATA_DIR / "orders.csv", low_memory=False)
customers = pd.read_csv(DATA_DIR / "customers.csv", low_memory=False)
exp = pd.read_csv(DATA_DIR / "experiment_assignment.csv", low_memory=False)
riders = pd.read_csv(DATA_DIR / "riders.csv", low_memory=False)
stores = pd.read_csv(DATA_DIR / "stores.csv", low_memory=False)
cost_rider = pd.read_csv(DATA_DIR / "cost_rider_by_hour.csv", low_memory=False)

with open(DATA_DIR / "cost_sheet.json", "r", encoding="utf-8") as f:
    cost_sheet = json.load(f)

lines = ["# Day 2 Data Cleaning & Reconciliation Summary\n"]
lines.append(f"- Raw `orders.csv` rows: `{len(orders_raw):,}`")

# 1. Drop test orders
test_mask = orders_raw["is_test"].fillna(False).astype(bool)
test_count = int(test_mask.sum())
df = orders_raw[~test_mask].copy()
lines.append(f"- Test orders removed (`is_test == True`): `{test_count:,}` (remaining: `{len(df):,}`)")

# 2. Exact duplicate rows
exact_dups = int(df.duplicated().sum())
df = df.drop_duplicates().copy()
lines.append(f"- Exact duplicate rows removed: `{exact_dups:,}` (remaining: `{len(df):,}`)")

# 3. Audit cross-system order_id overlaps before deduplicating
dup_ids_mask = df.duplicated(subset=["order_id"], keep=False)
overlap_ids = df.loc[dup_ids_mask, "order_id"].nunique()
source_priority = {"app": 0, "legacy_pos": 1}
df["_src_rank"] = df["source_system"].map(source_priority).fillna(9)

# Check if conflicting statuses/GMVs exist on duplicate order_ids
grouped_conflicts = (
    df.loc[dup_ids_mask]
    .groupby("order_id")
    .agg(
        n_rows=("order_id", "size"),
        n_sources=("source_system", "nunique"),
        n_statuses=("status", "nunique"),
        gmv_spread=("gmv", lambda s: float(s.max() - s.min())),
    )
)
conflict_count = int(((grouped_conflicts["n_statuses"] > 1) | (grouped_conflicts["gmv_spread"] > 1e-6)).sum())

df = df.sort_values(["order_id", "_src_rank"]).drop_duplicates(subset=["order_id"], keep="first").drop(columns=["_src_rank"])
id_dups_removed = len(orders_raw) - test_count - exact_dups - len(df)
lines.append(f"- Duplicate `order_id`s audited: `{overlap_ids:,}` (`{conflict_count:,}` with status/GMV conflicts); extra rows removed (kept `app` over `legacy_pos`): `{id_dups_removed:,}`")
lines.append(f"- Unique orders after deduplication: `{len(df):,}`")

# 4. UTC -> IST timestamp normalization
ts_parsed = pd.to_datetime(df["created_at"], utc=True, errors="coerce")
df["order_ts_ist"] = ts_parsed.dt.tz_convert("Asia/Kolkata")
df["order_date_ist"] = df["order_ts_ist"].dt.date
df["order_hour_ist"] = df["order_ts_ist"].dt.hour
df["is_night_window"] = df["order_hour_ist"].between(0, 3)

# 5. City standardization
df["city_raw"] = df["city"]
df["city"] = normalize_city(df["city"])
lines.append(f"- Standardized `city` counts: `{df['city'].value_counts().to_dict()}`")

# 6. Status & revenue-safe flags
status_counts = df["status"].value_counts(dropna=False).to_dict()
lines.append(f"- Status counts (post-clean): `{status_counts}`")
df["is_delivered"] = df["status"] == "DELIVERED"
df["is_refunded"] = df["status"] == "REFUNDED"
df["is_cancelled"] = df["status"] == "CANCELLED"
df["net_gmv_eligible"] = np.where(df["status"] == "DELIVERED", df["gmv"] - df["discount"], 0.0)

# 7. Join integrity check
orphans_cust = int((~df["customer_id"].isin(customers["customer_id"])).sum())
orphans_exp = int((~df["customer_id"].isin(exp["customer_id"])).sum())
orphans_store = int((~df["store_id"].isin(stores["store_id"])).sum())
orphans_rider = int((~df["rider_id"].isin(riders["rider_id"])).sum())
lines.append(f"- Join orphans (customers/exp/stores/riders): `{orphans_cust}` / `{orphans_exp}` / `{orphans_store}` / `{orphans_rider}`")

# 8. Launch-night window check (2026-09-28 through 2026-11-22 = 56 nights)
night_df = df[df["is_night_window"]].copy()
distinct_dates_ge_launch = int(df.loc[df["order_date_ist"] >= pd.to_datetime("2026-09-28").date(), "order_date_ist"].nunique())
night_dates_ge_launch = int(night_df.loc[night_df["order_date_ist"] >= pd.to_datetime("2026-09-28").date(), "order_date_ist"].nunique())
lines.append(f"- Distinct order dates >= 2026-09-28: `{distinct_dates_ge_launch}` | Night-window (00:00-03:59 IST) distinct dates >= launch: `{night_dates_ge_launch}`")

# Save cleaned tables (note: ensure data/cleaned/ is gitignored if large/raw)
df.to_parquet(OUT_DIR / "orders_clean.parquet", index=False)
LOG_PATH.write_text("\n".join(lines), encoding="utf-8")
print(f"Day 2 cleaning complete! Rows: {len(df):,} | Saved {LOG_PATH}")