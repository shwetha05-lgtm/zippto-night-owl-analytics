import json
from pathlib import Path
import numpy as np
import pandas as pd

DATA_DIR = Path("data")
CLEAN_PATH = DATA_DIR / "cleaned" / "orders_clean.parquet"
OUT_MD = Path("logs/day4_unit_economics.md")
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

# Filter to post-launch night window for night unit economics
night = df[(df["order_date_ist"] >= launch_date) & (df["is_night_window"])].copy()

# Merge rider hourly cost & experiment group
night = night.merge(
    rider_cost[["hour", "rider_cost_per_order"]],
    left_on="order_hour_ist",
    right_on="hour",
    how="left",
)
night = night.merge(exp[["customer_id", "experiment_group"]], on="customer_id", how="left")

# Safe column fallbacks in case discount/delivery_fee names vary slightly
discount_col = "discount" if "discount" in night.columns else "discount_amount"
fee_col = "delivery_fee" if "delivery_fee" in night.columns else "delivery_fee_inr"

discount_vals = night[discount_col].fillna(0.0) if discount_col in night.columns else 0.0
fee_vals = night[fee_col].fillna(0.0) if fee_col in night.columns else 0.0

# Revenue & variable costs on delivered orders
is_del = night["is_delivered"].astype(bool)
night["net_revenue"] = np.where(
    is_del,
    margin_rate * (night["gmv"].fillna(0.0) - discount_vals) + fee_vals,
    0.0,
)
night["variable_cost"] = np.where(
    is_del,
    pkg_cost + night["rider_cost_per_order"].fillna(0.0),
    0.0,
)
night["cm_before_store"] = night["net_revenue"] - night["variable_cost"]

# Store-night fixed cost allocation (uses night-enabled flag if present)
night_flag_cols = [c for c in stores.columns if "night" in c.lower() and stores[c].dtype == bool]
if night_flag_cols:
    enabled_stores = set(stores.loc[stores[night_flag_cols[0]], "store_id"])
    store_nights = night[night["store_id"].isin(enabled_stores)][["store_id", "order_date_ist"]].drop_duplicates()
else:
    store_nights = night[["store_id", "order_date_ist"]].drop_duplicates()

store_nights["store_night_cost"] = store_night_cost
orders_per_store_night = (
    night.groupby(["store_id", "order_date_ist"])["order_id"]
    .transform("count")
    .clip(lower=1)
)
night = night.merge(
    store_nights,
    on=["store_id", "order_date_ist"],
    how="left",
)
night["store_night_cost"] = night["store_night_cost"].fillna(0.0)
night["allocated_store_cost"] = night["store_night_cost"] / orders_per_store_night
night["cm_after_store"] = night["cm_before_store"] - night["allocated_store_cost"]

# Summary by experiment group
grp = (
    night.groupby("experiment_group", dropna=False)
    .agg(
        orders=("order_id", "count"),
        delivered_orders=("is_delivered", "sum"),
        net_revenue=("net_revenue", "sum"),
        variable_cost=("variable_cost", "sum"),
        cm_before_store=("cm_before_store", "sum"),
        allocated_store_cost=("allocated_store_cost", "sum"),
        cm_after_store=("cm_after_store", "sum"),
    )
)
grp["cm_after_per_order"] = grp["cm_after_store"] / grp["orders"].clip(lower=1)

# Break-even orders per store-night estimate (using average night delivered net revenue & variable cost)
del_night = night[is_del]
avg_nr = del_night["net_revenue"].mean() if len(del_night) else 0.0
avg_vc = del_night["variable_cost"].mean() if len(del_night) else 0.0
cm_per_del = avg_nr - avg_vc
breakeven_orders = (store_night_cost / cm_per_del) if cm_per_del > 0 else np.inf

lines = [
    "# Day 4 Unit Economics (Post-Launch Night Window)\n",
    f"- Total store-nights charged: `{len(store_nights):,}` (`{len(store_nights) * store_night_cost:,.2f}` INR fixed night cost)",
    f"- Delivered night avg net revenue / variable cost: `{avg_nr:,.2f}` / `{avg_vc:,.2f}` (CM/delivered order: `{cm_per_del:,.2f}`)",
    f"- Approx. break-even delivered orders per store-night: `{breakeven_orders:,.1f}`\n",
    "## Experiment Group Contribution Margin",
    grp.to_markdown(floatfmt=",.2f"),
]

OUT_MD.write_text("\n".join(lines), encoding="utf-8")
print(f"Day 4 unit economics complete! Saved {OUT_MD}")