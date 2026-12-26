import json
from pathlib import Path
import numpy as np
import pandas as pd
import streamlit as st

st.set_page_config(page_title="Zippto Night Owl Dashboard", layout="wide")
st.title("Zippto Night Owl — Round 2 Dashboard")
st.caption("Post-launch unit economics, experiment readout & city/store drill-down")

DATA_DIR = Path("data")
CLEAN_PATH = DATA_DIR / "cleaned" / "orders_clean.parquet"

@st.cache_data
def load_data():
    df = pd.read_parquet(CLEAN_PATH)
    rider = pd.read_csv(DATA_DIR / "cost_rider_by_hour.csv", low_memory=False)
    exp = pd.read_csv(DATA_DIR / "experiment_assignment.csv", low_memory=False)
    stores = pd.read_csv(DATA_DIR / "stores.csv", low_memory=False)
    with open(DATA_DIR / "cost_sheet.json", "r", encoding="utf-8") as f:
        costs = json.load(f)

    df["order_date_ist"] = pd.to_datetime(df["order_date_ist"]).dt.date
    if "city" not in df.columns and "city" in stores.columns:
        df = df.merge(stores[["store_id", "city"]], on="store_id", how="left")
    df = df.merge(rider[["hour", "rider_cost_per_order"]], left_on="order_hour_ist", right_on="hour", how="left")
    df = df.merge(exp[["customer_id", "experiment_group"]], on="customer_id", how="left")

    disc_col = "discount" if "discount" in df.columns else "discount_amount"
    fee_col = "delivery_fee" if "delivery_fee" in df.columns else "delivery_fee_inr"
    is_del = df["is_delivered"].astype(bool)

    df["net_revenue"] = np.where(
        is_del,
        float(costs["gross_margin_on_goods"]) * (df["gmv"].fillna(0.0) - df[disc_col].fillna(0.0)) + df[fee_col].fillna(0.0),
        0.0,
    )
    df["variable_cost"] = np.where(is_del, float(costs["packaging_cost_per_order"]) + df["rider_cost_per_order"].fillna(0.0), 0.0)
    df["cm_before_store"] = df["net_revenue"] - df["variable_cost"]
    df["week"] = pd.to_datetime(df["order_date_ist"]).dt.to_period("W").astype(str)

    def band(h):
        if 0 <= h < 4:
            return "00-04 (Night)"
        if 4 <= h < 12:
            return "04-12 (Morning)"
        if 12 <= h < 18:
            return "12-18 (Afternoon)"
        return "18-24 (Evening)"

    df["hour_band"] = df["order_hour_ist"].apply(band)
    return df, stores, costs

df, stores, costs = load_data()
launch_date = pd.to_datetime("2026-09-28").date()
post = df[(df["is_delivered"].astype(bool)) & (df["order_date_ist"] >= launch_date)].copy()

# Sidebar filters (M5)
cities = sorted(post["city"].dropna().unique())
bands = ["00-04 (Night)", "04-12 (Morning)", "12-18 (Afternoon)", "18-24 (Evening)"]
weeks = sorted(post["week"].unique())
groups = sorted(post["experiment_group"].dropna().unique())

sel_cities = st.sidebar.multiselect("City", cities, default=cities)
sel_bands = st.sidebar.multiselect("Hour Band", bands, default=bands)
sel_weeks = st.sidebar.multiselect("Week", weeks, default=weeks)
sel_groups = st.sidebar.multiselect("Experiment Group", groups, default=groups)

f = post[
    post["city"].isin(sel_cities)
    & post["hour_band"].isin(sel_bands)
    & post["week"].isin(sel_weeks)
    & post["experiment_group"].isin(sel_groups)
]

# KPIs
c1, c2, c3, c4 = st.columns(4)
c1.metric("Orders", f"{len(f):,}")
c2.metric("GMV (INR)", f"{f['gmv'].sum():,.0f}")
c3.metric("AOV (INR)", f"{f['gmv'].mean():,.2f}" if len(f) else "0.00")
c4.metric("CM Before Store / Order", f"{f['cm_before_store'].mean():,.2f}" if len(f) else "0.00")

# Fee-waiver sensitivity toggle
waive = st.checkbox("Simulate delivery_fee waiver on free_delivery orders")
fee_col = "delivery_fee" if "delivery_fee" in f.columns else "delivery_fee_inr"
cm_series = f["cm_before_store"] - np.where(f["experiment_group"] == "free_delivery", f[fee_col].fillna(0.0), 0.0) if waive else f["cm_before_store"]
f = f.assign(cm_modeled=cm_series)

st.subheader("City Performance")
st.dataframe(
    f.groupby("city").agg(orders=("order_id", "count"), gmv=("gmv", "sum"), cm_avg=("cm_modeled", "mean")).round(2),
    use_container_width=True,
)

st.subheader("Weekly Orders by Experiment Group")
st.line_chart(f.pivot_table(index="week", columns="experiment_group", values="order_id", aggfunc="count", fill_value=0))

st.subheader("Store Drill-Down")
selected_city = st.selectbox("Drill into city", sel_cities if sel_cities else cities)
st.dataframe(
    f[f["city"] == selected_city]
    .groupby("store_id")
    .agg(orders=("order_id", "count"), gmv=("gmv", "sum"), cm_avg=("cm_modeled", "mean"))
    .sort_values("cm_avg")
    .round(2),
    use_container_width=True,
)