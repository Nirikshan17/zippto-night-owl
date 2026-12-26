# Zippto Night Owl – SQL Analysis Results

**Database:** DuckDB  
**Analysis:** 12 Business Questions

## Q1. Total Delivered Orders

| Metric | Result |
|---|---:|
| Delivered Orders | 316,981 |

## Q2. Net GMV by City

| City | Net GMV (₹) | Rank |
|---|---:|---:|
| Bengaluru | 32,123,771.74 | 1 |
| Mumbai | 29,164,027.49 | 2 |
| Gurugram | 17,073,372.66 | 3 |
| Hyderabad | 16,815,852.52 | 4 |

## Q3. Night Order Share

| Night Orders | Total Orders | Night Order Share |
|---:|---:|---:|
| 29,343 | 173,726 | 16.89% |

## Q4. Average Order Value: Day vs Night

| Time Period | Delivered Orders | Average Order Value (₹) |
|---|---:|---:|
| Day | 144,383 | 575.30 |
| Night | 29,343 | 475.08 |

## Q5. On-Time Delivery Performance

| Time Period | Delivered Orders | On-Time Orders | On-Time % |
|---|---:|---:|---:|
| Day | 144,383 | 96,136 | 66.58% |
| Night | 29,343 | 23,566 | 80.31% |

## Q6. Contribution Margin: Day vs Night

| Metric | Day | Night |
|---|---:|---:|
| Delivered Orders | 144,383 | 29,343 |
| Net Revenue (₹) | 19,736,432.55 | 3,253,201.95 |
| Variable Cost (₹) | 6,036,951 | 1,907,295 |
| Fixed Cost (₹) | 0 | 2,097,600 |
| Contribution Margin (₹) | 13,699,481.55 | -751,693.05 |
| Contribution per Order (₹) | 94.88 | -25.62 |

## Q7. City-Level Night Profitability

| City | Night Orders | Fixed Cost (₹) | Contribution per Night Order (₹) |
|---|---:|---:|---:|
| Hyderabad | 5,061 | 524,400 | -56.49 |

## Q8. Night Repeat Customer Rate

| Night Customers | Repeat Night Customers | Repeat Rate |
|---:|---:|---:|
| 8,968 | 7,687 | 85.72% |

## Q9. Refund Rate: Day vs Night

| Time Period | Delivered GMV (₹) | Refunded GMV (₹) | Refund Rate |
|---|---:|---:|---:|
| Day | 83,063,651.18 | 1,503,782.75 | 1.81% |
| Night | 13,940,154.26 | 378,998.28 | 2.72% |

## Q10. Duplicate Order Removal

| Metric | Result |
|---|---:|
| Raw Rows | 340,249 |
| Unique Order IDs | 336,547 |
| Duplicate Rows Removed | 3,702 |

## Q11. UTC Timestamp Quality

| Metric | Result |
|---|---:|
| Raw UTC Timestamp Rows | 102,224 |

## Q12. Free-Delivery Experiment

| Experiment Group | Assigned Users | Night Orders | Orders per Assigned User | Lift |
|---|---:|---:|---:|---:|
| Control | 20,902 | 13,589 | 0.6501 | — |
| Free Delivery | 21,098 | 15,754 | 0.7467 | 14.85% |

---

## Key Observations

1. Bengaluru generated the highest net GMV among the four cities.
2. Night orders represented 16.89% of total orders.
3. Night delivery had better on-time performance than daytime delivery.
4. Night operations had negative contribution after fixed and variable costs.
5. Night repeat customer rate was 85.72%.
6. Night refund rate was higher than daytime refund rate.
7. The free-delivery group recorded more night orders per assigned user than the control group.