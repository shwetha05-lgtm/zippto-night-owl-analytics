# Day 3 EDA, Boundary Check & M2 KPIs

## 1. Launch-Window Boundary Check (00:00-03:59 IST)
- Distinct dates >= 2026-09-28: `57`
- Min date: `2026-09-28` (`652` orders)
- Max date: `2026-11-23` (`612` orders)
- Dates after 2026-11-22: `{'2026-11-23': 612}`

## 2. Revenue-Safe KPI Summary (All Valid Dates >= Launch)
- **All Post-Launch**: `130,112` orders | Delivered: `122,604` (`94.23%`) | Refunded: `3.11%` | Cancelled: `2.66%` | Delivered GMV: `68,500,792.45` | Net GMV: `67,083,362.50` | AOV: `558.72`
- **Night (00:00-03:59 IST)**: `35,835` orders | Delivered: `34,293` (`95.70%`) | Refunded: `1.84%` | Cancelled: `2.46%` | Delivered GMV: `19,711,061.57` | Net GMV: `19,310,260.99` | AOV: `574.78`
- **Day (04:00-23:59 IST)**: `94,277` orders | Delivered: `88,311` (`93.67%`) | Refunded: `3.59%` | Cancelled: `2.74%` | Delivered GMV: `48,789,730.88` | Net GMV: `47,773,101.51` | AOV: `552.48`

## 3. City Breakdown (Night Window, Delivered Orders)
| city      |    orders |    gross_gmv |      net_gmv |   avg_discount |
|:----------|----------:|-------------:|-------------:|---------------:|
| Bengaluru | 11,703.00 | 6,647,580.42 | 6,510,801.18 |          11.69 |
| Mumbai    | 10,582.00 | 6,120,190.72 | 5,999,607.16 |          11.40 |
| Gurugram  |  6,064.00 | 3,511,457.43 | 3,439,257.06 |          11.91 |
| Hyderabad |  5,944.00 | 3,431,833.00 | 3,360,595.59 |          11.98 |

## 4. Experiment Assignment Check (Night Window)
- Columns in `experiment_assignment.csv`: `['experiment_group', 'assigned_at']`
| experiment_group   |      orders |   delivered_rate |        net_gmv |
|:-------------------|------------:|-----------------:|---------------:|
| control            | 17,791.0000 |           0.9563 | 9,562,537.5900 |
| free_delivery      | 18,044.0000 |           0.9577 | 9,747,723.4000 |

## 5. Cost Structure Keys
- `cost_sheet.json` keys: `['gross_margin_on_goods', 'packaging_cost_per_order', 'night_store_cost_per_store_per_night_inr', 'notes']`
- `cost_rider_by_hour.csv` columns: `['hour', 'rider_cost_per_order']`
- `cost_rider_by_hour.csv` shape: `(24, 2)`