# Day 1 Raw Data Audit Summary

## `orders.csv`
- Rows: `340,249` | Columns: `15`
- Columns: `['order_id', 'customer_id', 'store_id', 'rider_id', 'city', 'created_at', 'source_system', 'status', 'gmv', 'discount', 'delivery_fee', 'promo_code', 'promised_minutes', 'delivered_minutes', 'is_test']`
- Null counts: `{'promo_code': 280899, 'delivered_minutes': 18921}`

## `customers.csv`
- Rows: `42,000` | Columns: `3`
- Columns: `['customer_id', 'city', 'signup_date']`
- Null counts: None

## `experiment_assignment.csv`
- Rows: `42,000` | Columns: `3`
- Columns: `['customer_id', 'experiment_group', 'assigned_at']`
- Null counts: None

## `riders.csv`
- Rows: `240` | Columns: `2`
- Columns: `['rider_id', 'city']`
- Null counts: None

## `stores.csv`
- Rows: `28` | Columns: `3`
- Columns: `['store_id', 'city', 'night_enabled']`
- Null counts: None

## `cost_rider_by_hour.csv`
- Rows: `24` | Columns: `2`
- Columns: `['hour', 'rider_cost_per_order']`
- Null counts: None

## `cost_sheet.json`
```json
{
  "gross_margin_on_goods": 0.22,
  "packaging_cost_per_order": 7.0,
  "night_store_cost_per_store_per_night_inr": 2300.0,
  "notes": "Net revenue = 22% of (GMV - discount) + delivery fee. Night store cost applies to night-enabled stores for every night (00:00-04:00 IST) since launch, spread over that store-night's orders."
}
```

## Orders Deep Checks
- Exact duplicate rows: `1,133`
- Duplicate `order_id` rows: `7,404`
- `source_system` counts: `{'app': 238025, 'legacy_pos': 102224}`
- `is_test` counts: `{False: 339332, True: 917}`
- `status` counts: `{'DELIVERED': 321328, 'REFUNDED': 10128, 'CANCELLED': 8793}`
- Unique `city` variants (13): `['BLR', 'Bangalore', 'Bengaluru', 'Bombay', 'Gurgaon', 'Gurugram', 'Hyd', 'Hyderabad', 'Mumbai', 'bengaluru ', 'gurugram', 'hyderabad ', 'mumbai']`
- Timestamp column `created_at` UTC (`Z` suffix) rows: `102,224`
- Min IST date: `2026-08-03 06:00:34+05:30` | Max IST date: `2026-11-23 05:03:47+05:30`
- Distinct dates >= 2026-09-28: `57`

## Join Integrity Checks
- Orders `customer_id` not in `customers`: `917`
- Orders `store_id` not in `stores`: `0`
- Orders `rider_id` not in `riders`: `0`
- Orders `customer_id` not in `experiment_assignment`: `917`