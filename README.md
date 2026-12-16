# Dental Operating Gain Bridge

An interactive FP&A portfolio project that explains how operating gain moves
from Budget to Actual. All default scenarios are illustrative USD
examples. This is an independent demo.

## Try a scenario

1. Select a model: fully insured PMPM, PPO procedure mix, DHMO capitation,
   or self-funded ASO.
2. Open **Edit budget and actual assumptions** and replace the example
   inputs with your own hypothetical assumptions.
3. For bulk entry, open **Load your own data**, download the selected model’s CSV template, replace the numbers, then upload it and click **Apply uploaded assumptions**. Download and retain a copy of your input CSV to reuse the scenario in a later session.
4. Review the waterfall, commentary and monthly P&L. Download the bridge as a CSV.

Try the PPO model and change Actual Crown share from 8% to 6.5% to see how
procedure mix affects gain. In the ASO model, employer claims and administrator
operating gain are shown separately.

## How the bridge works

The bridge replaces groups of inputs in a fixed order and reports the change
in modeled gain after each replacement. Later steps pick up interaction
effects. Baseline and endpoint P&Ls reconcile to the bridge.

The app generates commentary from the calculated impacts and changed inputs.
It requires no API key. Use hypothetical or shareable figures in a public demo.

## Run locally

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

## Deploy

Create a GitHub repository, put these project files in its root, and select
that repository, its main branch and `app.py` in Streamlit Community Cloud.
After you deploy, add your live app URL here for readers.
