# Zippto Night Owl — CFO Decision Memo

**Subject:** Financial viability of midnight-to-4 AM delivery  
**Analysis period:** 28 September – 23 November 2026  
**Timezone:** IST

## Executive Summary

The night-delivery business generated 29,343 delivered orders, representing 16.89% of delivered orders since launch. The reported operating result must distinguish variable contribution from fully loaded contribution after fixed night-store costs.

Using the supplied cost assumptions and charging all night-enabled store-nights—including nights with zero orders—the existing contribution-margin output reports total night contribution of **−₹7,52,161 (−₹25.63 per night order)** over the analysis window. This is the central economic finding: late-night demand exists, but the current store-cost structure makes the service loss-making.

## Key Findings

- **Demand:** 29,343 delivered night orders; 16.89% of all delivered orders since launch.
- **Average order value:** ₹475.08 at night versus ₹575.30 during the day.
- **Delivery performance:** 80.31% on-time at night versus 66.58% during the day.
- **Variable contribution margin:** ₹45.85 per night order before fixed night-store operating costs.
- **Fixed night-store cost:** ₹20,97,600 over the modelled operating window.
- **Fully loaded night contribution:** −₹7,52,161, or −₹25.63 per night order.
- **City performance:** Hyderabad had the weakest reported night margin (−₹56.51/order); Bengaluru was closest to break-even (−₹5.62/order).

## Free-Delivery Experiment

The analysis reports 0.7467 night orders per assigned user in the free-delivery group versus 0.6501 in control, a 14.86% observed lift. This is an order-frequency result, not proof of incremental profit. Experiment contribution margin is shown before shared fixed night-store costs; those costs should not be arbitrarily assigned to randomized user groups.

## Recommendations

1. Do not make free delivery a permanent nationwide offer based on order lift alone.
2. Prioritize controlled operational improvements in Bengaluru, the closest city to night break-even.
3. Review Hyderabad and Gurugram store costs, staffing, and order density.
4. Test minimum order values, targeted discounts, and improved delivery-fee recovery.
5. Continue only with a controlled test that measures incremental contribution margin and has a pre-agreed stop/go threshold.

## Decision

**Continue only with targeted optimization and controlled testing.** Do not expand night operations indiscriminately until fully loaded contribution margin improves and demand gains are sustained.

## Definitions and Caveats

- Night means orders placed from 00:00 through 03:59 IST.
- The fixed night-store cost applies to every night-enabled store for every night in the analysis window, even when that store has no orders.
- Variable contribution margin excludes fixed night-store cost; fully loaded night contribution deducts it.
- Q10 duplicate-row count must refer to exact duplicate rows, not every repeated order ID. The raw dataset audit found **1,133 exact duplicate rows**. Repeated delivered order IDs are a separate cleaning step and must not be reported as exact duplicate rows.
- The raw dataset audit found **102,224** legacy rows with UTC timestamps (source_system = legacy_pos).
