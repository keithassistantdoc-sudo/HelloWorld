# Weekly Job Performance Dashboard

This repository contains a Streamlit dashboard for tracking weekly labor, billing, and profitability metrics by job.

## Run locally

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
streamlit run dashboard.py
```

## Required input columns

- Week Ending
- Job Number
- Job Desc
- CSM
- Paid Reg Hours
- Billed Reg Hours
- Contract Reg Hours
- Non Bill Reg Hours
- Paid OT
- Billed OT
- Non Billed OT Hours
- Real OT
- Revenue
- PayRoll

## What the dashboard includes

- Week-over-week KPI cards
- Trends for Revenue, Payroll, GP$, GP%, DL%, Non Bill %
- Paid vs billed vs contract hour trends
- Top 10 jobs by revenue
- Detailed job table with threshold-based conditional highlighting (configurable in sidebar)
- Download button to export the current filtered snapshot as CSV
