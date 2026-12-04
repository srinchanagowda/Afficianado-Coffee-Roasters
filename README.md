# Product Optimization & Revenue Contribution Analysis
### Afficionado Coffee Roasters, 2025
<https://afficianado-coffee-roasters-wylrnaeb9y6cncotkwbu5z.streamlit.app/>
An analysis of which menu items earn their place at three Afficionado Coffee Roasters stores (Astoria, Hell's Kitchen, Lower Manhattan), plus an interactive Streamlit dashboard to explore the same data.

## What this project answers

- Which products drive revenue, and does the best-selling item also earn the most?
- How concentrated is revenue? Does an 80/20 pattern hold?
- Which products are candidates for pruning, and which should be pushed harder?

## Deliverables

| File | What it is |
|---|---|
| `app.py` | Streamlit dashboard (filters, KPIs, ranking, donut, quadrant scatter, Pareto curve, efficiency table with CSV export) |
| `Afficionado_Research_Paper.docx` | Full write-up: validation, EDA, recommendations, roadmap |
| `Afficionado_Government_Executive_Summary.docx` | Brief for municipal, economic-development and tax audiences |
| `Afficionado_Coffee_Roasters.xlsx` | Source data (not included here; place it next to `app.py`) |

## Dataset

149,116 sales lines, one row per line, 2025, 80 SKUs in 9 categories, 3 stores.

Columns: `transaction_id`, `year`, `transaction_time`, `transaction_qty`, `unit_price`, `store_id`, `store_location`, `product_id`, `product_category`, `product_type`, `product_detail`.

Known limits of the data:

- No `Balance`, cost, discount or tax column.
- `transaction_time` is time of day only, with no calendar date.
- Every transaction ID appears once, so the file has no baskets and cross-selling cannot be measured directly.

## Metrics

- **Revenue** = `transaction_qty` x `unit_price`
- **Product contribution (%)** = product revenue / total revenue of the selected stores and categories
- **Category share (%)** = category revenue / total revenue
- **Efficiency score** = revenue per unit sold
- **Pareto ratio** = number of top SKUs needed to reach 80% of cumulative revenue
- **Quadrants** = units and revenue each split at the median: Hero items, High-volume drivers, Niche items, Underperformers

## Run the dashboard

```bash
pip install streamlit pandas plotly openpyxl
streamlit run app.py
```

The app looks for `Afficionado_Coffee_Roasters.xlsx` in the same folder. You can also upload a CSV or XLSX from the sidebar. The sidebar also has a data-quality report showing rows removed for nulls, non-positive values and duplicates (zero on this file).

## Headline results

- Total sales $698,812, 214,470 units.
- Earl Grey (regular) is #1 by units but #26 by revenue. Sustainably Grown Organic hot chocolate (large) is #1 by revenue but #11 by units.
- 43 of 80 SKUs (54%) are needed to reach 80% of revenue. The menu is flatter than the 80/20 rule.
- The bottom 20 SKUs bring in 5.1% of revenue, mostly loose tea, packaged chocolate and slower bean lines.
- Large sizes sell nearly as many units as regular ($238.0K vs $199.8K in revenue).
- Coffee beans are under 1% of units but 5.7% of revenue; Hell's Kitchen sells them at nearly twice the share of the other stores.

## Recommendations in brief

1. Retire packaged dark chocolate, trim loose tea to three SKUs, and reduce beans to six or seven lines.
2. Push large sizes and hot chocolate on the menu board.
3. Test a morning bakery prompt and copy Hell's Kitchen's bean display in Astoria.
4. Capture basket ID, date, cost, discount and tax so pruning can be decided on margin, not revenue alone.

## Notes

- The brief mentioned Benchmark, Liberator and Magical Cold Brew. None of these appear in the file, so the analysis covers only the menu in the data.
- Pruning candidates are a shortlist. Final decisions need cost data.
- Price inconsistencies on 15 SKUs are flagged for explanation, not treated as violations.

## Project structure

```
.
├── app.py
├── Afficionado_Coffee_Roasters.xlsx
├── Afficionado_Research_Paper.docx
├── Afficionado_Government_Executive_Summary.docx
└── README.md
```
