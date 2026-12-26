# Zippto Night Owl — Round 2 Analysis
Solo submission for India AI Open 2026 (Data Analyst – Gen AI Build Track).

## Problem Statement
Evaluate whether Zippto's post-launch night-window delivery pilot (starting `2026-09-28`) is genuinely profitable on a unit-economics basis, whether the `free_delivery` experiment drives profitable lift, and which cities/stores justify continuing night operations.

## How to Reproduce
Run the scripts in order from the repository root:
1. `python scripts/01_audit.py` — Raw data profiling & schema check (`logs/day1_*.md`)
2. `python scripts/02_clean.py` — Cleaning, filtering & reconciliation (`data/cleaned/orders_clean.parquet`)
3. `python scripts/03_eda_kpis.py` — EDA, launch-window boundary check & M2 KPIs
4. `python scripts/04_unit_economics.py` — Post-launch night unit economics & experiment CM
5. `python scripts/05_sensitivity_breakeven.py` — `delivery_fee` waiver sensitivity, break-even & city/store breakdown

## Key Findings
- **Headline night unit economics look profitable:** Post-launch (`>= 2026-09-28`) delivered orders average `138.88` INR net revenue vs. `65.00` INR variable cost (`73.88` INR CM/delivered order), needing `~31.1` delivered orders per store-night to break even.
- **Data-integrity catch (`delivery_fee` parity):** Both `control` (`~14.71` INR/order) and `free_delivery` (`~14.74` INR/order) show nearly identical `delivery_fee` charges in the raw data. If real fee waivers (`259,200.00` INR) happened outside this column, `free_delivery` CM after store cost flips from **`+12.50` INR/order (`+225,512.40` INR)** down to **`-1.87` INR/order (`-33,687.60` INR)**.
- **Selective city rollout:** Bengaluru (`+322,826.26` INR raw / `+233,726.26` INR waived) and Mumbai (`+266,413.58` INR raw / `+185,038.58` INR waived) carry night profitability, while Hyderabad (`-82,268.97` INR raw) and Gurugram (`-70,963.45` INR raw) drive the losses. Only `52.4%` (`837 / 1,596`) of store-nights break even (median `21.0` delivered orders vs. `~31.1` needed).

## Folders
- `scripts/`: End-to-end Python pipeline (`01` through `05`)
- `logs/`: Chronological daily outputs, audit notes, and sensitivity tables