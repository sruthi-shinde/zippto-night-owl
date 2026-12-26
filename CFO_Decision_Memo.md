# Zippto Night Owl — CFO Decision Memo

**Subject:** Financial viability of midnight-to-4 AM delivery  
**Analysis period:** 28 September – 22 November 2026  
**Timezone:** IST

## Executive Summary

Zippto's late-night delivery initiative generated **29,343 delivered night orders**, representing **16.89%** of all delivered orders since launch. After charging all 16 night-enabled stores for each of the 56 calendar nights in the analysis window—including store-nights with zero orders—the service generated a negative contribution of **₹6,31,513 (−₹21.52 per night order)**.

Daytime orders generated **+₹97.17 contribution per order**. The current night operating model is therefore not financially sustainable without changes to price, order density, rider cost, or store operating cost.

## Key Findings

- **Demand:** 29,343 night orders; 16.89% of all delivered orders since launch.
- **Average order value:** ₹475.08 at night versus ₹575.30 during the day.
- **On-time delivery:** 80.31% at night versus 66.58% during the day.
- **Variable contribution margin:** ₹48.71 per night order before fixed night-store cost.
- **Fixed night-store cost:** ₹20,60,800 (16 stores × 56 nights × ₹2,300).
- **Fully loaded contribution:** −₹6,31,513 total, or −₹21.52 per night order.
- **City performance:** Hyderabad was weakest at −₹52.14 per night order, followed by Gurugram (−₹50.65), Mumbai (−₹9.41), and Bengaluru (−₹1.77).

## Free-Delivery Experiment

The experiment included 42,000 assigned users: 21,098 in free delivery and 20,902 in control.

Free delivery increased night orders per assigned user from **0.6501** to **0.7467**, an observed lift of **14.85%**. However, variable contribution margin per assigned user was lower in the free-delivery group (₹25.70) than in control (₹38.43). Order lift should therefore not be treated as evidence of improved profitability.

The weekly order-frequency uplift declined from 36.57% in week 40 to approximately zero in week 47. Experiment contribution margin is reported before shared fixed night-store cost; those fixed costs are not arbitrarily assigned to randomized user groups.

## Recommendations

1. Do not make free delivery a permanent nationwide offer based on order lift alone.
2. Prioritize targeted operational improvements in Bengaluru, the closest city to night break-even.
3. Review Hyderabad and Gurugram store operating costs, staffing, and order density.
4. Test minimum order values, targeted discounts, and improved delivery-fee recovery.
5. Continue only with a controlled test that measures incremental contribution margin and uses a pre-agreed stop/go threshold.

## Decision

**Continue only with targeted optimization and controlled testing.** Do not expand night operations indiscriminately until fully loaded contribution margin improves and demand gains are sustained.

## Definitions and Data-Quality Notes

- Night means orders placed from 00:00 through 03:59 IST.
- Since launch means orders placed on or after 28 September 2026, 00:00 IST.
- Contribution margin follows the supplied cost sheet: 22% of (GMV − discount) plus delivery fee, less rider cost and packaging cost. Refunds are analysed separately for net GMV and refund-rate questions; they are not deducted from this defined margin.
- Fixed night-store costs are charged to every night-enabled store for all 56 calendar nights in the delivered-order analysis window, including store-nights with zero orders.
- The raw data contains **1,133 exact full-row duplicate copies**. Broader canonical de-duplication by parent order ID + status collapses **3,702 rows in total**, including those exact copies; the additional 2,569 rows are repeated business keys with differing fields.
- **102,224** raw records have UTC Z timestamps and are converted to IST.
