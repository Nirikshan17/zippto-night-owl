# M7 – AI Judgment

## 1. Where AI Helped

AI tools were used as an assistant during the project to:

- Understand the business requirements and break them into manageable tasks.
- Help write and debug Python code for data cleaning and analysis.
- Assist in creating SQL queries and calculating business KPIs.
- Help develop the Streamlit dashboard and its interactive filters.
- Organise the findings into a CFO memo.

## 2. How AI Answers Were Verified

AI-generated suggestions were not accepted without checking.

- Compared row counts before and after data cleaning.
- Checked duplicate order IDs and verified city standardisation.
- Validated UTC-to-IST timestamp conversions.
- Recalculated contribution margin using the provided cost assumptions.
- Compared dashboard KPIs against independently generated analysis results.
- Checked experiment results using statistical tests.

## 3. One Place Where AI Was Wrong

During dashboard development, an AI-assisted calculation used only 56 calendar nights instead of the full 57-day analysis period.

This resulted in an understated night store fixed cost of ₹2,060,800 instead of ₹2,097,600.

After checking the calculation against the analysis period and the 16 night-enabled stores, the error was corrected.

The corrected fixed cost is ₹2,097,600, and the overall contribution margin is ₹12,947,788.50.

## 4. Human Judgment

AI helped accelerate development, but business decisions were based on validated data, financial calculations and statistical evidence. Final recommendations were reviewed against the actual project requirements.