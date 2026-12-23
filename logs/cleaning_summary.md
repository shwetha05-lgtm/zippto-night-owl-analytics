# Day 2 Data Cleaning & Reconciliation Summary

- Raw `orders.csv` rows: `340,249`
- Test orders removed (`is_test == True`): `917` (remaining: `339,332`)
- Exact duplicate rows removed: `1,127` (remaining: `338,205`)
- Duplicate `order_id`s audited: `2,558` (`0` with status/GMV conflicts); extra rows removed (kept `app` over `legacy_pos`): `2,558`
- Unique orders after deduplication: `335,647`
- Standardized `city` counts: `{'Bengaluru': 113433, 'Mumbai': 102716, 'Gurugram': 60086, 'Hyderabad': 59412}`
- Status counts (post-clean): `{'DELIVERED': 316981, 'REFUNDED': 10005, 'CANCELLED': 8661}`
- Join orphans (customers/exp/stores/riders): `0` / `0` / `0` / `0`
- Distinct order dates >= 2026-09-28: `57` | Night-window (00:00-03:59 IST) distinct dates >= launch: `57`