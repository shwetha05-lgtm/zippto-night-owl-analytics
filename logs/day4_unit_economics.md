# Day 4 Unit Economics (Post-Launch Night Window)

- Total store-nights charged: `912` (`2,097,600.00` INR fixed night cost)
- Delivered night avg net revenue / variable cost: `138.88` / `65.00` (CM/delivered order: `73.88`)
- Approx. break-even delivered orders per store-night: `31.1`

## Experiment Group Contribution Margin
| experiment_group   |    orders |   delivered_orders |   net_revenue |   variable_cost |   cm_before_store |   allocated_store_cost |   cm_after_store |   cm_after_per_order |
|:-------------------|----------:|-------------------:|--------------:|----------------:|------------------:|-----------------------:|-----------------:|---------------------:|
| control            | 17,791.00 |          17,013.00 |  2,358,953.27 |    1,105,845.00 |      1,253,108.27 |           1,042,613.25 |       210,495.01 |                11.83 |
| free_delivery      | 18,044.00 |          17,280.00 |  2,403,699.15 |    1,123,200.00 |      1,280,499.15 |           1,054,986.75 |       225,512.40 |                12.50 |
## Data Integrity Note — `delivery_fee` Parity
- Post-launch (`>= 2026-09-28`) night-window `delivery_fee` totals are nearly identical per order across both experiment arms:
  - `control`: `17,791` orders | `261,660.00` INR total (`~14.71` INR/order)
  - `free_delivery`: `18,044` orders | `265,980.00` INR total (`~14.74` INR/order)
- **Caveat:** If `free_delivery` actually waived the delivery fee outside this column, deducting ~`14.74` INR/order would shift `free_delivery` CM after store cost from `+12.50` INR/order to roughly `-2.24` INR/order.