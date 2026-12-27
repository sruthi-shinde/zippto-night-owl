# Zippto Night Owl — Answers to the 12 Business Questions

**Analysis window:** delivered orders on or after 28 September 2026, 00:00 IST  
**Night:** 00:00–03:59 IST  
**Data source:** supplied Zippto Night Owl v1.1 files and cost sheet  
**SQL:** `prepare.sql` builds the tables; `analysis.sql` contains the query for each numbered question.

| Q | Answer |
|---|---|
| 1 | **316,981** cleaned delivered orders (all 16 weeks). |
| 2 | Net GMV since launch: Bengaluru **₹32,123,771.74**; Mumbai **₹29,164,027.49**; Gurugram **₹17,017,372.66**; Hyderabad **₹16,815,852.52**. |
| 3 | Night orders are **16.89%** of delivered orders since launch. |
| 4 | Average GMV/order: Night **₹475.08**; Day **₹575.30**. |
| 5 | On-time delivery: Night **80.31%**; Day **66.58%**. |
| 6 | Fully loaded contribution/order: Night **−₹21.52**; Day **+₹97.17**. |
| 7 | Most negative city night contribution/order: **Hyderabad, −₹52.14**. |
| 8 | Night repeat rate: **85.72%** of customers with at least one night order placed two or more night orders. |
| 9 | Refund GMV as a share of GMV: Night **2.719%**; Day **1.810%**. |
| 10 | **1,133 exact full-row duplicate copies**. Separately, canonical de-duplication by parent order ID + status collapsed **3,702 rows in total**, including the 1,133 exact copies. |
| 11 | **102,224** raw rows have UTC Z timestamps. |
| 12 | Night orders/assigned user: Free delivery **0.746706** (15,754 orders / 21,098 users); Control **0.650129** (13,589 / 20,902); observed lift **14.85%**. |

## Calculation notes

- Q2 net GMV = delivered GMV minus linked refund GMV, grouped by city.
- Q6 net revenue follows the supplied cost sheet: 0.22 × (GMV − discount) + delivery fee. Subtract rider cost, packaging cost, and—only for night orders—the full fixed store-night cost.
- The operating cost window is 28 September through 22 November 2026 inclusive: **56 nights × 16 night-enabled stores × ₹2,300 = ₹20,60,800**. Every night-enabled store-night in this window is charged, including zero-order store-nights.
- Refunds are linked to the parent order for Q2 and Q9, but the supplied contribution-margin formula does not deduct refunds.
- Q10 distinguishes exact duplicate copies from broader repeated business keys. The 3,702 figure is not 3,702 exact full-row duplicates.
