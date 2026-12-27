# Zippto Night Owl — Night Delivery Business Analysis

India AI Open · Round 2 · Data Analyst (Gen AI) Build

## Project overview

This project evaluates whether midnight-to-4 AM delivery is economically viable. It analyses delivered orders, city-level net GMV, night/day behaviour, contribution margin, refunds, repeat usage, and the free-delivery experiment.

- **Night:** 00:00–03:59 IST.
- **Since launch:** orders from 28 September 2026, 00:00 IST.
- **Analysis endpoint:** last delivered-order date in the cleaned dataset (22 November 2026).
- **Operating-cost window:** 56 calendar nights. All 16 night-enabled stores are charged for every night in the window, including store-nights with zero orders.

## Run locally

Python 3.10+ is recommended.

```bash
pip install -r requirements.txt
python clean_data.py
python contribution_margin.py
streamlit run app.py
```

The Streamlit app runs the cleaning step before loading metrics, so its results are built from `orders.csv` using the same cleaning rules as the analysis scripts.

To run the DuckDB query workflow from the repository root:

```bash
duckdb zippto.duckdb < prepare.sql
duckdb zippto.duckdb < analysis.sql
```

The first script prepares the cleaned tables; the second runs the 12 business-question queries.

## Main files

| File | Purpose |
|---|---|
| `orders.csv` | Raw transactional data |
| `clean_data.py` | Timestamp standardization, city normalization, and de-duplication |
| `cleaned_orders.csv` | Generated cleaned transaction data |
| `contribution_margin.py` | Night/day and city contribution-margin calculations |
| `prepare.sql` | DuckDB tables, cleaning and cost-window preparation |
| `analysis.sql` | SQL answers for the 12 business questions |
| `contribution_margin_night_day.csv` | Night vs day margin output |
| `contribution_margin_by_city.csv` | Fully loaded night margin by city |
| `app.py` | Interactive Streamlit dashboard |
| `answers.md` | Answers to all 12 business questions |
| `CFO_Decision_Memo.md` | Executive decision memo |
| `questions.md` | Competition problem statement and definitions |

## Key business findings

- 316,981 cleaned delivered orders across the full dataset.
- Night orders are 16.89% of delivered orders since launch.
- Fully loaded night contribution is **−₹21.52 per order**, compared with **+₹97.17** during the day.
- Hyderabad has the weakest city-level night contribution (**−₹52.14 per order**).
- Free delivery increased observed night orders per assigned user by 14.85%, but variable contribution per assigned user was lower in the free-delivery group.

See [answers.md](answers.md) for the 12 detailed answers and [CFO_Decision_Memo.md](CFO_Decision_Memo.md) for the decision and recommendations.

## Methodology notes

- Net revenue follows the supplied cost sheet: 22% × (GMV − discount) + delivery fee.
- Rider and packaging costs are subtracted from net revenue.
- The total night-store fixed cost is 16 stores × 56 nights × ₹2,300 = ₹20,60,800.
- Refunds are linked to the parent order for net-GMV and refund-rate analysis. They are not subtracted from the specified contribution-margin formula.
- The raw source has 1,133 exact full-row duplicate copies. The broader parent-order-ID + status de-duplication collapses 3,702 rows in total; these are reported separately to avoid conflating exact duplicates with repeated business keys.


## Submission links

- [Final business analysis report (PDF)](report.pdf)
- [Markdown report and methodology](report.md)
- [CFO decision memo](CFO_Decision_Memo.md)
- [Answers to the 12 business questions](answers.md)
- [Live Streamlit dashboard](https://zippto-night-owl-sruthi.streamlit.app/)
- [SQL preparation and analysis](prepare.sql) · [12 question queries](analysis.sql)
