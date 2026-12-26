import json
from pathlib import Path
import numpy as np
import pandas as pd

DATA_DIR = Path("data")
CLEAN_PATH = DATA_DIR / "cleaned" / "orders_clean.parquet"
OUT_MD = Path("logs/day6_12q_and_m4.md")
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

# Dates & launch flag
df["order_date_ist"] = pd.to_datetime(df["order_date_ist"]).dt.date
launch_date = pd.to_datetime("2026-09-28").date()
df["since_launch"] = df["order_date_ist"] >= launch_date

# Merge helper columns
if "city" not in df.columns and "city" in stores.columns:
    df = df.merge(stores[["store_id", "city"]], on="store_id", how="left")

df = df.merge(
    rider_cost[["hour", "rider_cost_per_order"]],
    left_on="order_hour_ist",
    right_on="hour",
    how="left",
)
df = df.merge(exp[["customer_id", "experiment_group"]], on="customer_id", how="left")

discount_col = "discount" if "discount" in df.columns else "discount_amount"
fee_col = "delivery_fee" if "delivery_fee" in df.columns else "delivery_fee_inr"
refund_col = next((c for c in ["refund_amount", "refund_gmv", "refund"] if c in df.columns), None)
ontime_col = next((c for c in ["is_on_time", "on_time", "delivered_on_time"] if c in df.columns), None)

# Filter to cleaned, delivered orders
delivered = df[df["is_delivered"].astype(bool)].copy()
post = delivered[delivered["since_launch"]].copy()

# Net revenue & variable cost
post["net_revenue"] = margin_rate * (post["gmv"].fillna(0.0) - post[discount_col].fillna(0.0)) + post[fee_col].fillna(0.0)
post["variable_cost"] = pkg_cost + post["rider_cost_per_order"].fillna(0.0)
post["cm_before_store"] = post["net_revenue"] - post["variable_cost"]

# Night fixed store-night cost (including store-nights with 0 orders if night-enabled)
night_flag_cols = [c for c in stores.columns if "night" in c.lower() and stores[c].dtype == bool]
if night_flag_cols:
    enabled_stores = stores.loc[stores[night_flag_cols[0]], "store_id"].unique()
else:
    enabled_stores = post.loc[post["is_night_window"], "store_id"].unique()

all_post_dates = sorted(post["order_date_ist"].unique())
total_store_nights = len(enabled_stores) * len(all_post_dates)
total_night_store_cost = total_store_nights * store_night_cost

# Allocate fixed night store cost across night delivered orders for city/overall CM
post_night = post[post["is_night_window"]].copy()
post_day = post[~post["is_night_window"]].copy()

# Per-city store-night cost
city_store_counts = (
    stores[stores["store_id"].isin(enabled_stores)]
    .groupby("city")["store_id"]
    .nunique()
    .to_dict()
)

def city_cm_night(g):
    city = g.name
    n_stores = city_store_counts.get(city, 0)
    fixed_cost = n_stores * len(all_post_dates) * store_night_cost
    return (g["cm_before_store"].sum() - fixed_cost) / max(len(g), 1)

# --- Compute M3: 12 Business Questions ---
q1_delivered_16w = len(delivered)

if refund_col:
    post["net_gmv"] = post["gmv"].fillna(0.0) - post[refund_col].fillna(0.0)
    q9_night_refund = post_night[refund_col].fillna(0.0).sum() / max(post_night["gmv"].fillna(0.0).sum(), 1) * 100
    q9_day_refund = post_day[refund_col].fillna(0.0).sum() / max(post_day["gmv"].fillna(0.0).sum(), 1) * 100
else:
    post["net_gmv"] = post["gmv"].fillna(0.0)
    q9_night_refund = q9_day_refund = np.nan

q2_net_gmv_city = post.groupby("city")["net_gmv"].sum().sort_values(ascending=False)
q3_night_share = len(post_night) / max(len(post), 1) * 100
q4_aov_night = post_night["gmv"].mean()
q4_aov_day = post_day["gmv"].mean()

if ontime_col:
    q5_ontime_night = post_night[ontime_col].astype(bool).mean() * 100
    q5_ontime_day = post_day[ontime_col].astype(bool).mean() * 100
else:
    q5_ontime_night = q5_ontime_day = np.nan

q6_cm_night = (post_night["cm_before_store"].sum() - total_night_store_cost) / max(len(post_night), 1)
q6_cm_day = post_day["cm_before_store"].mean()

q7_city_cm = post_night.groupby("city").apply(city_cm_night, include_groups=False).sort_values()
q7_worst_city = q7_city_cm.index[0]

cust_night_counts = post_night.groupby("customer_id")["order_id"].count()
q8_repeat_rate = (cust_night_counts >= 2).mean() * 100

# Q12: Experiment (night orders per assigned user)
assigned_counts = exp.groupby("experiment_group")["customer_id"].nunique()
night_orders_by_grp = post_night.groupby("experiment_group")["order_id"].count()
exp_rate = (night_orders_by_grp / assigned_counts).dropna()
lift_pct = (exp_rate.get("free_delivery", 0) - exp_rate.get("control", 0)) / max(exp_rate.get("control", 1e-9), 1e-9) * 100

# --- M4: Significance (Welch t-test approx via normal) & Weekly Novelty ---
user_night = post_night.groupby("customer_id")["order_id"].count().rename("n_night")
user_df = exp[["customer_id", "experiment_group"]].drop_duplicates().merge(user_night, on="customer_id", how="left")
user_df["n_night"] = user_df["n_night"].fillna(0.0)
user_df["converted"] = (user_df["n_night"] > 0).astype(float)

fd = user_df.loc[user_df["experiment_group"] == "free_delivery", "n_night"]
ct = user_df.loc[user_df["experiment_group"] == "control", "n_night"]
diff = fd.mean() - ct.mean()
se = np.sqrt(fd.var(ddof=1) / len(fd) + ct.var(ddof=1) / len(ct))
ci_low, ci_high = diff - 1.96 * se, diff + 1.96 * se
z_stat = diff / max(se, 1e-9)

# Weekly novelty check (night orders per week by experiment group)
post_night["week_start"] = pd.to_datetime(post_night["order_date_ist"]).dt.to_period("W").apply(lambda p: p.start_time.date())
novelty = post_night.pivot_table(index="week_start", columns="experiment_group", values="order_id", aggfunc="count", fill_value=0)

# --- M2: Hour-band breakdown ---
def hour_band(h):
    if 0 <= h < 4:
        return "00-04 (Night)"
    elif 4 <= h < 12:
        return "04-12 (Morning)"
    elif 12 <= h < 18:
        return "12-18 (Afternoon)"
    else:
        return "18-24 (Evening)"

post["hour_band"] = post["order_hour_ist"].apply(hour_band)
hb_tbl = post.groupby("hour_band").agg(
    orders=("order_id", "count"),
    gmv_mean=("gmv", "mean"),
    cm_before_store_mean=("cm_before_store", "mean"),
)

# --- Build Markdown Output ---
lines = [
    "# Day 6: 12 Business Questions (M3), Experiment Stats (M4) & Hour Bands (M2)\n",
    "## M3: Key Answers (Cleaned, Delivered Orders)",
    f"- **Q1. Delivered orders (all 16 weeks):** `{q1_delivered_16w:,}`",
    "- **Q2. Net GMV by city since launch (ranked):**",
    q2_net_gmv_city.to_frame("net_gmv").to_markdown(floatfmt=",.2f"),
    f"- **Q3. Night share of orders since launch:** `{q3_night_share:.2f}%`",
    f"- **Q4. AOV (GMV) since launch:** Night = `{q4_aov_night:,.2f}` INR | Day = `{q4_aov_day:,.2f}` INR",
    f"- **Q5. On-time % since launch:** Night = `{q5_ontime_night:.2f}%` | Day = `{q5_ontime_day:.2f}%`",
    f"- **Q6. CM per order since launch (incl. {total_store_nights:,} store-nights):** Night = `{q6_cm_night:,.2f}` INR | Day = `{q6_cm_day:,.2f}` INR",
    f"- **Q7. Worst city (CM per night order):** `{q7_worst_city}` (`{q7_city_cm.iloc[0]:,.2f}` INR/order)",
    q7_city_cm.to_frame("cm_per_night_order").to_markdown(floatfmt=",.2f"),
    f"- **Q8. Night repeat rate (>=2 night orders):** `{q8_repeat_rate:.2f}%`",
    f"- **Q9. Refund rate since launch:** Night = `{q9_night_refund:.2f}%` | Day = `{q9_day_refund:.2f}%`",
    "- **Q10 & Q11:** Pull exact duplicate & UTC row counts from `logs/day1_*.md` / `logs/day2_*.md`.",
    f"- **Q12. Experiment night orders/assigned user:** `free_delivery` = `{exp_rate.get('free_delivery', 0):.4f}` | `control` = `{exp_rate.get('control', 0):.4f}` | Lift = `{lift_pct:+.2f}%`",
    "\n## M4: Experiment Readout (Statistical Significance & Novelty)",
    f"- **Assigned users:** `free_delivery` = `{assigned_counts.get('free_delivery', 0):,}` | `control` = `{assigned_counts.get('control', 0):,}`",
    f"- **Difference (`free_delivery - control`):** `{diff:+.4f}` orders/user | **95% CI:** `[{ci_low:+.4f}, {ci_high:+.4f}]` | **z-stat:** `{z_stat:.2f}`",
    "- **Weekly novelty check (night order counts by week):**",
    novelty.to_markdown(),
    "\n## M2: Hour-Band Unit Economics (Before Fixed Night Store Cost)",
    hb_tbl.to_markdown(floatfmt=",.2f"),
]

OUT_MD.write_text("\n".join(lines), encoding="utf-8")
print(f"Done! Saved {OUT_MD}\n")
print("\n".join(lines))