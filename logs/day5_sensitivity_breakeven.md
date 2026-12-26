# Day 5: Sensitivity & Store-Night Break-Even Analysis

## 1. `delivery_fee` Waiver Sensitivity (Post-Launch Night Window)
| experiment_group   |    orders |   delivered |     cm_raw |   fee_waived_impact |   cm_waived |   cm_raw_per_order |   cm_waived_per_order |
|:-------------------|----------:|------------:|-----------:|--------------------:|------------:|-------------------:|----------------------:|
| control            | 17,791.00 |   17,013.00 | 210,495.01 |                0.00 |  210,495.01 |              11.83 |                 11.83 |
| free_delivery      | 18,044.00 |   17,280.00 | 225,512.40 |          259,200.00 |  -33,687.60 |              12.50 |                 -1.87 |

## 2. Store-Night Profitability Summary
- Total store-nights: `1,596`
- Profitable store-nights (`cm_after_store > 0`): `837` (`52.4%`)
- Unprofitable store-nights (`cm_after_store <= 0`): `759` (`47.6%`)
- Median delivered orders per store-night: `21.0`

## 3. City-Level Night Performance
| city      |    orders |   delivered |   cm_after_store |   cm_after_store_waived |   cm_per_order |
|:----------|----------:|------------:|-----------------:|------------------------:|---------------:|
| Bengaluru | 12,224.00 |   11,703.00 |       322,826.26 |              233,726.26 |          26.41 |
| Mumbai    | 11,061.00 |   10,582.00 |       266,413.58 |              185,038.58 |          24.09 |
| Gurugram  |  6,320.00 |    6,064.00 |       -70,963.45 |             -116,173.45 |         -11.23 |
| Hyderabad |  6,230.00 |    5,944.00 |       -82,268.97 |             -125,783.97 |         -13.21 |

## 4. Bottom 5 Stores (Lowest Night CM After Store Cost)
| store_id   |   orders |   delivered |   cm_after_store |
|:-----------|---------:|------------:|-----------------:|
| SHYD00     |   859.00 |      816.00 |       -69,878.43 |
| SGUR01     |   875.00 |      842.00 |       -69,388.45 |
| SHYD02     |   896.00 |      848.00 |       -68,825.49 |
| SGUR02     |   921.00 |      878.00 |       -66,585.07 |
| SHYD01     |   922.00 |      878.00 |       -66,298.94 |
## Scope Note — Store-Night Count
- Day 4 charged `912` store-nights (`2,097,600.00` INR fixed night cost) using the `stores.csv` night-enabled flag filter. Day 5 counts `1,596` unique `(store_id, order_date_ist)` pairs across the entire post-launch night order slice regardless of the night-enabled flag to evaluate break-even across all active store-nights.