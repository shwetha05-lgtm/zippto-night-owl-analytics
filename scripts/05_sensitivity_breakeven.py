import json
from pathlib import Path
import numpy as np
import pandas as pd

DATA_DIR = Path("data")
CLEAN_PATH = DATA_DIR / "cleaned" / "orders_clean.parquet"
OUT_MD = Path("logs/day5_sensitivity_breakeven.md")
OUT_MD.parent.mkdir(parents=True, exist_ok=True)

df = pd.read_parquet(CLEAN_PATH)
rider_cost = pd.read_csv(DATA_DIR / "cost_rider_by_hour.csv", low_memory=False)
exp = pd.read_csv(DATA_DIR / "experiment_assignment.csv", low_memory=False)
stores = pd.read_csv(DATA_DIR / "stores.csv", low_memory=False)

with open(DATA_DIR / "cost_sheet.json", "r", encoding="utf-8") as f:
    cost_sheet = json.load(f)

margin_rate = float(cost_sheet["gross_margin_on_goods"])
pkg_cost = float(cost_sheet["packaging_cost_per_order"])
store_night_cost = float(cost_sheet["night_store_cost_per_store_per_night_inr"])

df["order_date_ist"] = pd.to_datetime(df["order_date_ist"]).dt.date
launch_date = pd.to_datetime("2026-09-28").date()

# Filter to post-launch night window
night = df[(df["order_date_ist"] >= launch_date) & (df["is_night_window"])].copy()

# Merge rider cost, experiment group, and city (if available in stores.csv)
night = night.merge(
    rider_cost[["hour", "rider_cost_per_order"]],
    left_on="order_hour_ist",
    right_on="hour",
    how="left",
)
night = night.merge(exp[["customer_id", "experiment_group"]], on="customer_id", how="left")
if "city" in stores.columns and "city" not in night.columns:
    night = night.merge(stores[["store_id", "city"]], on="store_id", how="left")

discount_col = "discount" if "discount" in night.columns else "discount_amount"
fee_col = "delivery_fee" if "delivery_fee" in night.columns else "delivery_fee_inr"
is_del = night["is_delivered"].astype(bool)

# Baseline (raw data as recorded)
night["net_revenue"] = np.where(
    is_del,
    margin_rate * (night["gmv"].fillna(0.0) - night[discount_col].fillna(0.0)) + night[fee_col].fillna(0.0),
    0.0,
)
night["variable_cost"] = np.where(
    is_del,
    pkg_cost + night["rider_cost_per_order"].fillna(0.0),
    0.0,
)
night["cm_before_store"] = night["net_revenue"] - night["variable_cost"]

# Fixed store-night cost allocation
night_flag_cols = [c for c in stores.columns if "night" in c.lower() and stores[c].dtype == bool]
if night_flag_cols:
    enabled_stores = set(stores.loc[stores[night_flag_cols[0]], "store_id"])
    store_nights = night[night["store_id"].isin(enabled_stores)][["store_id", "order_date_ist"]].drop_duplicates()
else:
    store_nights = night[["store_id", "order_date_ist"]].drop_duplicates()

store_nights["store_night_cost"] = store_night_cost
orders_per_store_night = night.groupby(["store_id", "order_date_ist"])["order_id"].transform("count").clip(lower=1)
night = night.merge(store_nights, on=["store_id", "order_date_ist"], how="left")
night["store_night_cost"] = night["store_night_cost"].fillna(0.0)
night["allocated_store_cost"] = night["store_night_cost"] / orders_per_store_night
night["cm_after_store"] = night["cm_before_store"] - night["allocated_store_cost"]

# Sensitivity: subtract delivery_fee on delivered free_delivery orders (assuming fee was actually waived)
fee_waived = np.where((is_del) & (night["experiment_group"] == "free_delivery"), night[fee_col].fillna(0.0), 0.0)
night["cm_after_store_waived"] = night["cm_after_store"] - fee_waived

# 1. Experiment sensitivity table
sens = (
    night.groupby("experiment_group", dropna=False)
    .agg(
        orders=("order_id", "count"),
        delivered=("is_delivered", "sum"),
        cm_raw=("cm_after_store", "sum"),
        fee_waived_impact=("cm_after_store_waived", lambda s: (night.loc[s.index, "cm_after_store"] - s).sum()),
        cm_waived=("cm_after_store_waived", "sum"),
    )
)
sens["cm_raw_per_order"] = sens["cm_raw"] / sens["orders"].clip(lower=1)
sens["cm_waived_per_order"] = sens["cm_waived"] / sens["orders"].clip(lower=1)

# 2. Store-night break-even stats
sn_perf = (
    night.groupby(["store_id", "order_date_ist"])
    .agg(
        delivered=("is_delivered", "sum"),
        cm_after_store=("cm_after_store", "sum"),
    )
    .reset_index()
)
total_sn = len(sn_perf)
profitable_sn = int((sn_perf["cm_after_store"] > 0).sum())
pct_profitable = (profitable_sn / total_sn * 100) if total_sn else 0.0

lines = [
    "# Day 5: Sensitivity & Store-Night Break-Even Analysis\n",
    "## 1. `delivery_fee` Waiver Sensitivity (Post-Launch Night Window)",
    sens.to_markdown(floatfmt=",.2f"),
    "\n## 2. Store-Night Profitability Summary",
    f"- Total store-nights: `{total_sn:,}`",
    f"- Profitable store-nights (`cm_after_store > 0`): `{profitable_sn:,}` (`{pct_profitable:.1f}%`)",
    f"- Unprofitable store-nights (`cm_after_store <= 0`): `{total_sn - profitable_sn:,}` (`{100 - pct_profitable:.1f}%`)",
    f"- Median delivered orders per store-night: `{sn_perf['delivered'].median():.1f}`",
]

# 3. City breakdown (if city column exists)
if "city" in night.columns:
    city_tbl = (
        night.groupby("city", dropna=False)
        .agg(
            orders=("order_id", "count"),
            delivered=("is_delivered", "sum"),
            cm_after_store=("cm_after_store", "sum"),
            cm_after_store_waived=("cm_after_store_waived", "sum"),
        )
        .sort_values("cm_after_store", ascending=False)
    )
    city_tbl["cm_per_order"] = city_tbl["cm_after_store"] / city_tbl["orders"].clip(lower=1)
    lines.append("\n## 3. City-Level Night Performance")
    lines.append(city_tbl.to_markdown(floatfmt=",.2f"))

# 4. Bottom 5 stores by CM after store cost
store_tbl = (
    night.groupby("store_id")
    .agg(
        orders=("order_id", "count"),
        delivered=("is_delivered", "sum"),
        cm_after_store=("cm_after_store", "sum"),
    )
    .sort_values("cm_after_store", ascending=True)
    .head(5)
)
lines.append("\n## 4. Bottom 5 Stores (Lowest Night CM After Store Cost)")
lines.append(store_tbl.to_markdown(floatfmt=",.2f"))

OUT_MD.write_text("\n".join(lines), encoding="utf-8")
print(f"Day 5 complete! Saved {OUT_MD}")