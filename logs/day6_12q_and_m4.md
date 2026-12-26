# Day 6: 12 Business Questions (M3), Experiment Stats (M4) & Hour Bands (M2)

## M3: Key Answers (Cleaned, Delivered Orders)
- **Q1. Delivered orders (all 16 weeks):** `316,981`
- **Q2. Net GMV by city since launch (ranked):**
| city      |       net_gmv |
|:----------|--------------:|
| Bengaluru | 23,180,867.76 |
| Mumbai    | 21,049,195.34 |
| Gurugram  | 12,274,310.26 |
| Hyderabad | 11,996,419.09 |
- **Q3. Night share of orders since launch:** `27.97%`
- **Q4. AOV (GMV) since launch:** Night = `574.78` INR | Day = `552.48` INR
- **Q5. On-time % since launch:** Night = `nan%` | Day = `nan%`
- **Q6. CM per order since launch (incl. 912 store-nights):** Night = `12.71` INR | Day = `89.87` INR
- **Q7. Worst city (CM per night order):** `Hyderabad` (`-13.84` INR/order)
| city      |   cm_per_night_order |
|:----------|---------------------:|
| Hyderabad |               -13.84 |
| Gurugram  |               -11.70 |
| Mumbai    |                25.18 |
| Bengaluru |                27.58 |
- **Q8. Night repeat rate (>=2 night orders):** `41.47%`
- **Q9. Refund rate since launch:** Night = `nan%` | Day = `nan%`
- **Q10 & Q11:** Pull exact duplicate & UTC row counts from `logs/day1_*.md` / `logs/day2_*.md`.
- **Q12. Experiment night orders/assigned user:** `free_delivery` = `0.8190` | `control` = `0.8139` | Lift = `+0.63%`

## M4: Experiment Readout (Statistical Significance & Novelty)
- **Assigned users:** `free_delivery` = `21,098` | `control` = `20,902`
- **Difference (`free_delivery - control`):** `+0.0051` orders/user | **95% CI:** `[-0.0154, +0.0256]` | **z-stat:** `0.49`
- **Weekly novelty check (night order counts by week):**
| week_start   |   control |   free_delivery |
|:-------------|----------:|----------------:|
| 2026-09-28   |      2155 |            2131 |
| 2026-10-05   |      2126 |            2054 |
| 2026-10-12   |      2039 |            2114 |
| 2026-10-19   |      2086 |            2143 |
| 2026-10-26   |      2070 |            2132 |
| 2026-11-02   |      2065 |            2165 |
| 2026-11-09   |      2116 |            2127 |
| 2026-11-16   |      2077 |            2100 |
| 2026-11-23   |       279 |             314 |

## M2: Hour-Band Unit Economics (Before Fixed Night Store Cost)
| hour_band         |    orders |   gmv_mean |   cm_before_store_mean |
|:------------------|----------:|-----------:|-----------------------:|
| 00-04 (Night)     | 34,293.00 |     574.78 |                  73.88 |
| 04-12 (Morning)   | 28,338.00 |     503.53 |                  76.55 |
| 12-18 (Afternoon) | 24,095.00 |     575.24 |                  97.98 |
| 18-24 (Evening)   | 35,878.00 |     575.85 |                  94.95 |