# Zippto Night Owl
## Night-delivery business analysis and decision memo

**Analysis period:** 28 September – 22 November 2026  
**Timezone:** IST

## Executive Summary

Zippto generated **29,343 delivered night orders** since launch, equal to **16.89%** of post-launch delivered orders. After allocating fixed operating costs for all 16 night-enabled stores across the 56-night analysis window, including store-nights with zero orders, night delivery generated a total contribution of **−₹631,513 (−₹21.52 per night order)**. Day orders generated **+₹97.17 per order**.

| Metric | Result |
|---|---:|
| Night orders | 29,343 |
| Night share | 16.89% |
| Night AOV | ₹475.08 |
| Day AOV | ₹575.30 |
| Night on-time | 80.31% |
| Day on-time | 66.58% |
| Night CM/order | −₹21.52 |
| Day CM/order | +₹97.17 |

### Why the night economics are negative

Variable contribution before fixed store cost is ₹48.71 per night order. Fixed operating costs are material: 16 stores × 56 nights × ₹2,300 = ₹20,60,800. This reduces fully loaded contribution to −₹21.52 per night order.

### Recommended decision

1. Stop treating free delivery as a permanent growth lever.
2. Improve order density and store economics before expanding night operations.
3. Prioritize Bengaluru for controlled improvement; review Hyderabad and Gurugram first.
4. Test minimum order values, targeted discounts, and delivery-fee recovery.

**Decision:** Continue only with targeted optimization and controlled testing. Do not expand the night service indiscriminately until fully loaded contribution improves.

---

## Answers to the 12 Business Questions

All metrics use cleaned delivered orders. Night means 00:00–03:59 IST. Since launch means 28 September 2026, 00:00 IST onward.

| Q | Answer |
|---:|---|
| 1 | **316,981** cleaned delivered orders across the full dataset. |
| 2 | Net GMV: Bengaluru **₹32,123,771.74**; Mumbai **₹29,164,027.49**; Gurugram **₹17,017,372.66**; Hyderabad **₹16,815,852.52**. |
| 3 | Night orders are **16.89%** of delivered orders since launch. |
| 4 | Average GMV/order: Night **₹475.08**; Day **₹575.30**. |
| 5 | On-time delivery: Night **80.31%**; Day **66.58%**. |
| 6 | Fully loaded contribution/order: Night **−₹21.52**; Day **+₹97.17**. |
| 7 | Hyderabad has the most negative night contribution: **−₹52.14 per night order**. |
| 8 | Night repeat rate: **85.72%** of customers with at least one night order placed at least two. |
| 9 | Refund GMV as a share of GMV: Night **2.719%**; Day **1.810%**. |
| 10 | **1,133** exact full-row duplicate copies. Separately, canonical parent order_id + status de-duplication collapsed **3,702** rows in total, including the exact copies. |
| 11 | **102,224** raw rows have UTC Z timestamps. |
| 12 | Night orders/assigned user: Free delivery **0.746706** (15,754 / 21,098); Control **0.650129** (13,589 / 20,902); lift **14.85%**. |

## Contribution-margin calculation

Net revenue follows the supplied cost sheet: 0.22 × (GMV − discount) + delivery fee. Variable contribution subtracts rider cost and packaging cost. Night contribution then subtracts the full fixed night-store cost. Refunds are linked for net-GMV and refund-rate calculations, but are not deducted from this defined contribution-margin formula.

The operating-cost window is 28 September through 22 November 2026 inclusive: **56 nights × 16 night-enabled stores × ₹2,300 = ₹20,60,800**. Each night-enabled store-night is charged, including store-nights with zero orders.

## City Economics, Experiment and Data Quality

### Fully loaded night contribution by city

| City | Night orders | Fixed store cost | CM per night order |
|---|---:|---:|---:|
| Hyderabad | 5,061 | ₹5,15,200 | −₹52.14 |
| Gurugram | 5,239 | ₹5,15,200 | −₹50.65 |
| Mumbai | 8,973 | ₹5,15,200 | −₹9.41 |
| Bengaluru | 10,070 | ₹5,15,200 | −₹1.77 |

Each city has four night-enabled stores; city fixed cost is four stores × 56 nights × ₹2,300.

### Free-delivery experiment

| Group | Assigned users | Night orders | Orders/user | Variable CM/user |
|---|---:|---:|---:|---:|
| Control | 20,902 | 13,589 | 0.650129 | ₹38.43 |
| Free delivery | 21,098 | 15,754 | 0.746706 | ₹25.70 |

Free delivery lifted night orders per assigned user by **14.85%**, but variable contribution per assigned user was lower by about **₹12.72**. Weekly lift declined from 36.57% in week 40 to approximately zero in week 47. Shared fixed store costs are not assigned to experiment groups.

### Data-quality audit

| Check | Result | Treatment |
|---|---:|---|
| Raw rows | 340,249 | Source dataset |
| Exact duplicate full rows | 1,133 | Removed as exact copies |
| Additional repeated order_id + status rows | 2,569 | Keep earliest timestamp; distinguish from exact copies |
| Total canonical-key de-duplication | 3,702 | Includes the exact copies |
| Raw UTC Z timestamps | 102,224 | Convert legacy POS timestamps to IST |
| Test rows removed | 900 | Excluded from cleaned dataset |
| Final cleaned rows | 335,647 | 316,981 delivered; remainder refunds/cancellations |

### Limitations and interpretation

The experiment increased order frequency, but order lift alone does not establish profitable growth. Recommendations are based on the supplied contribution-margin definition and observed experiment results. Refunds are treated separately for net GMV and refund rate.

---

*Prepared from supplied Zippto Night Owl v1.1 data and cost assumptions.*
