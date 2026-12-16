import csv
from math import isfinite
from io import StringIO

import plotly.graph_objects as go
import streamlit as st

from model import MODELS, bridge, profit_and_loss

st.set_page_config(page_title="Dental Operating Gain", layout="wide", page_icon="📊")
st.title("Dental Operating Gain")
st.caption("Monthly FP&A portfolio demo • USD • Illustrative workbook scenarios")

product = st.sidebar.radio("Financial model", list(MODELS))
drivers = MODELS[product]
st.sidebar.caption("PMPM = per member per month · ASO = administrative services only")
columns = ("Driver", "Budget", "Actual")
template = StringIO()
template_writer = csv.writer(template)
template_writer.writerow(columns)
for driver in drivers:
    template_writer.writerow([
        driver.name, driver.budget, driver.actual,
    ])

with st.expander("Load your own data"):
    st.caption("Download the template for the selected model, replace the numbers, and upload the CSV. Keep the column and driver names.")
    st.download_button("Download input template", template.getvalue(),
                       "dental_model_inputs.csv", "text/csv", key=f"template-{product}")
    upload = st.file_uploader("Scenario CSV", type=["csv"], key=f"upload-{product}")
    if upload is not None and st.button("Apply uploaded assumptions", key=f"apply-{product}"):
        try:
            reader = csv.DictReader(StringIO(upload.getvalue().decode("utf-8-sig")))
            rows = list(reader)
            expected = {driver.name for driver in drivers}
            if tuple(reader.fieldnames or ()) != columns or len(rows) != len(expected) or {r["Driver"] for r in rows} != expected:
                raise ValueError("Use the template for the selected model and include each driver once.")
            by_driver = {row["Driver"]: row for row in rows}
            inputs = {}
            for side in columns[1:]:
                values = []
                for driver in drivers:
                    value = float(by_driver[driver.name][side])
                    if not isfinite(value) or value < 0 or (driver.name.endswith("(%)") and value > 100):
                        raise ValueError(f"Invalid value for {driver.name} in {side}.")
                    values.append(value)
                profit_and_loss(product, values)
                inputs[side] = values
        except (ValueError, TypeError, csv.Error) as error:
            st.error(str(error))
        else:
            for side, values in inputs.items():
                for i, value in enumerate(values):
                    st.session_state[f"{product}-{side}-{i}"] = value
            st.success("Assumptions loaded. The dashboard below reflects your data.")

with st.expander("Edit budget and actual assumptions"):
    left, right = st.columns(2)
    budget, actual = [], []
    for column, side, values in [(left, "Budget", budget), (right, "Actual", actual)]:
        with column:
            st.markdown(f"**{side}**")
            for i, driver in enumerate(drivers):
                default = driver.budget if side == "Budget" else driver.actual
                key = f"{product}-{side}-{i}"
                options = {} if key in st.session_state else {"value": float(default)}
                values.append(st.number_input(
                    driver.name, min_value=0.0,
                    max_value=100.0 if driver.name.endswith("(%)") else None,
                    step=10.0 ** -driver.decimals, format=f"%.{driver.decimals}f",
                    key=key, **options,
                ))
try:
    start, end, effects = bridge(product, budget, actual)
except ValueError as error:
    st.error(str(error))
    st.stop()


def usd(value):
    return f"-${abs(value):,.0f}" if value < 0 else f"${value:,.0f}"


variance = end - start
outcome = "favorable" if variance > 0 else "unfavorable" if variance < 0 else "on budget"
cards = st.columns(3)
cards[0].metric("Budget operating gain", usd(start))
cards[1].metric("Actual operating gain", usd(end))
cards[2].metric("Actual vs. budget", usd(variance), outcome, delta_color="off")

chart, notes = st.columns([2, 1])
with chart:
    st.subheader("Budget-to-actual bridge")
    moves = [(name, impact) for name, impact, _, _ in effects if abs(impact) >= .005]
    figure = go.Figure(go.Waterfall(
        x=["Budget", *[name for name, _ in moves], "Actual"],
        y=[start, *[impact for _, impact in moves], 0],
        measure=["absolute", *["relative"] * len(moves), "total"],
        text=[usd(start), *[usd(impact) for _, impact in moves], usd(end)],
        textposition="auto", increasing={"marker":{"color":"#168477"}},
        decreasing={"marker":{"color":"#C24455"}}, totals={"marker":{"color":"#294F79"}},
    ))
    figure.update_layout(height=420, margin=dict(l=12, r=12, t=34, b=24),
                         yaxis=dict(tickprefix="$", tickformat="~s"), showlegend=False)
    st.plotly_chart(figure, use_container_width=True)
    st.caption("Reconciled to actual operating gain. Drivers are applied left to right, so later steps include interaction effects.")
with notes:
    st.subheader("Variance commentary")
    st.write(f"Operating gain moved from **{usd(start)}** to **{usd(end)}**. "
             f"Variance is **{usd(abs(variance))} {outcome}**." if variance else
             f"Operating gain is on budget at **{usd(end)}**.")
    ranked = sorted(effects, key=lambda effect: abs(effect[1]), reverse=True)
    for name, impact, first, last in ranked[:3]:
        if abs(impact) < .005:
            continue
        changes = [
            f"{drivers[i].name} {budget[i]:,.{drivers[i].decimals}f} → {actual[i]:,.{drivers[i].decimals}f}"
            for i in range(first, last) if budget[i] != actual[i]
        ]
        direction = "raised" if impact > 0 else "reduced"
        st.markdown(f"- **{name}** {direction} gain by **{usd(abs(impact))}**. " + ", ".join(changes) + ".")
    st.caption("Commentary updates from the calculated bridge and editable assumptions.")

st.subheader("Monthly P&L reconciliation")
b = profit_and_loss(product, budget)
a = profit_and_loss(product, actual)
st.table([{"Line item": key, "Budget": usd(b[key]), "Actual": usd(a[key]),
           "Gain impact": usd(a[key] - b[key])} for key in b] +
         [{"Line item": "Operating gain", "Budget": usd(start), "Actual": usd(end),
           "Gain impact": usd(variance)}])
if product.startswith("ASO"):
    st.info("The employer funds claims. Administrator operating gain reflects ASO fees and service costs.")
    employer_claims = actual[0] * actual[2] * actual[5]
    st.metric("Illustrative actual employer claims", usd(employer_claims),
              usd(employer_claims - budget[0] * budget[2] * budget[5]), delta_color="off")

csv_output = StringIO()
writer = csv.writer(csv_output)
writer.writerow(["Product", "Bridge stage", "Driver", "Operating gain impact (USD)"])
for driver, impact, _, _ in effects:
    writer.writerow([product, "Budget to Actual", driver, f"{impact:.2f}"])
st.download_button("Download bridge as CSV", csv_output.getvalue(),
                   file_name="operating_gain_bridge.csv", mime="text/csv")
