import json
from pathlib import Path
import numpy as np
import pandas as pd

DATA_DIR = Path("data")
CLEAN_PATH = DATA_DIR / "cleaned" / "orders_clean.parquet"
LOG_PATH = Path("logs/day3_eda_kpis.md")
LOG_PATH.parent.mkdir(parents=True, exist_ok=True)

df = pd.read_parquet(CLEAN_PATH)
cost_rider = pd.read_csv(DATA_DIR / "cost_rider_by_hour.csv", low_memory=False)
exp = pd.read_csv(DATA_DIR / "experiment_assignment.csv", low_memory=False)
with open(DATA_DIR / "cost_sheet.json", "r", encoding="utf-8") as f:
    cost_sheet = json.load(f)

df["order_date_ist"] = pd.to_datetime(df["order_date_ist"]).dt.date
launch_date = pd.to_datetime("2026-09-28").date()
expected_end = pd.to_datetime("2026-11-22").date()

lines = ["# Day 3 EDA, Boundary Check & M2 KPIs\n"]

# 1. Check the 57th night-window date spillover
night_post = df[(df["is_night_window"]) & (df["order_date_ist"] >= launch_date)].copy()
date_counts = night_post.groupby("order_date_ist").size().sort_index()
lines.append("## 1. Launch-Window Boundary Check (00:00-03:59 IST)")
lines.append(f"- Distinct dates >= {launch_date}: `{len(date_counts)}`")
lines.append(f"- Min date: `{date_counts.index.min()}` (`{date_counts.iloc[0]:,}` orders)")
lines.append(f"- Max date: `{date_counts.index.max()}` (`{date_counts.iloc[-1]:,}` orders)")
extra_dates = date_counts[date_counts.index > expected_end]
if not extra_dates.empty:
    lines.append(f"- Dates after {expected_end}: `{ {str(k): int(v) for k, v in extra_dates.items()} }`")
else:
    lines.append(f"- No orders after {expected_end}.")

# 2. Overall & Night vs Day revenue-safe KPIs
lines.append("\n## 2. Revenue-Safe KPI Summary (All Valid Dates >= Launch)")
post = df[df["order_date_ist"] >= launch_date].copy()
for label, sub in [("All Post-Launch", post), ("Night (00:00-03:59 IST)", post[post["is_night_window"]]), ("Day (04:00-23:59 IST)", post[~post["is_night_window"]])]:
    total_orders = len(sub)
    delivered = sub[sub["is_delivered"]]
    refunded = sub[sub["is_refunded"]]
    cancelled = sub[sub["is_cancelled"]]
    gross_gmv_del = delivered["gmv"].sum()
    net_gmv_del = delivered["net_gmv_eligible"].sum()
    aov_del = delivered["gmv"].mean() if len(delivered) else 0.0
    del_rate = (len(delivered) / total_orders * 100) if total_orders else 0.0
    ref_rate = (len(refunded) / total_orders * 100) if total_orders else 0.0
    can_rate = (len(cancelled) / total_orders * 100) if total_orders else 0.0
    lines.append(
        f"- **{label}**: `{total_orders:,}` orders | Delivered: `{len(delivered):,}` (`{del_rate:.2f}%`) | "
        f"Refunded: `{ref_rate:.2f}%` | Cancelled: `{can_rate:.2f}%` | "
        f"Delivered GMV: `{gross_gmv_del:,.2f}` | Net GMV: `{net_gmv_del:,.2f}` | AOV: `{aov_del:,.2f}`"
    )

# 3. City-level Night Window Breakdown
lines.append("\n## 3. City Breakdown (Night Window, Delivered Orders)")
night_del = night_post[night_post["is_delivered"]].copy()
city_summary = (
    night_del.groupby("city")
    .agg(orders=("order_id", "size"), gross_gmv=("gmv", "sum"), net_gmv=("net_gmv_eligible", "sum"), avg_discount=("discount", "mean"))
    .sort_values("orders", ascending=False)
)
lines.append(city_summary.to_markdown(floatfmt=",.2f"))

# 4. Experiment Group Check (Night Window)
lines.append("\n## 4. Experiment Assignment Check (Night Window)")
night_exp = night_post.merge(exp, on="customer_id", how="left")
exp_cols = [c for c in exp.columns if c != "customer_id"]
lines.append(f"- Columns in `experiment_assignment.csv`: `{exp_cols}`")
if exp_cols:
    grp_col = exp_cols[0]
    grp_summary = (
        night_exp.groupby(grp_col)
        .agg(
            orders=("order_id", "size"),
            delivered_rate=("is_delivered", "mean"),
            net_gmv=("net_gmv_eligible", "sum"),
        )
    )
    lines.append(grp_summary.to_markdown(floatfmt=",.4f"))

# 5. Cost Sheet & Rider Cost Preview
lines.append("\n## 5. Cost Structure Keys")
lines.append(f"- `cost_sheet.json` keys: `{list(cost_sheet.keys())}`")
lines.append(f"- `cost_rider_by_hour.csv` columns: `{list(cost_rider.columns)}`")
lines.append(f"- `cost_rider_by_hour.csv` shape: `{cost_rider.shape}`")

LOG_PATH.write_text("\n".join(lines), encoding="utf-8")
print(f"Day 3 EDA complete! Saved {LOG_PATH}")