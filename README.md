@'
# Zippto Night Owl
## Late-Night Order Profitability and Experiment Analysis

**India AI Open – Round 2 | Data Analyst (Gen AI) – Build**

### Business Problem
Are late-night food delivery orders profitable, and should Zippto expand its free-delivery offer during late-night hours?

This project analyses order-level data to understand late-night contribution margins, customer behaviour, city performance, refunds, delivery operations, and the impact of a free-delivery experiment.

### Tools Used
- Python, Pandas, NumPy
- SQL (DuckDB)
- Streamlit
- Plotly
- Statistical testing

### Analysis Performed
1. **Data cleaning:** Removed duplicates and test orders, standardised city names, and corrected mixed UTC/IST timestamps.
2. **Unit economics:** Calculated net revenue, rider costs, packaging costs, fixed store costs, and contribution margins.
3. **SQL analysis:** Answered 12 business questions using DuckDB.
4. **Experiment analysis:** Compared control and free-delivery groups using conversion, order frequency, and contribution per assigned user.
5. **Dashboard:** Developed an interactive Streamlit dashboard with city, time-period, week, and experiment filters.
6. **Business recommendation:** Prepared a CFO memo and AI-judgment report.

### Key Findings

| Metric | Result |
|---|---:|
| Delivered orders since launch | 173,726 |
| Night delivered orders | 29,343 |
| Night share of orders | 16.89% |
| Day contribution margin | ₹13,699,481.55 |
| Night contribution margin | -₹751,693.05 |
| Night contribution per order | -₹25.62 |
| Overall contribution margin | ₹12,947,788.50 |

### Experiment Findings
- Free delivery increased night orders per assigned user by 14.85%.
- Conversion improvement was not statistically significant.
- Average contribution per assigned user decreased from ₹38.44 to ₹25.71.
- Recommendation: Do not roll out free delivery to all night customers. Test targeted offers and minimum-order-value conditions.

### Night-Time Definition
Night orders are orders placed from 00:00 to before 04:00 IST. The analysis period starts on 28 September 2026.

### Run the Dashboard Locally

Install dependencies:

```bash
pip install -r requirements.txt