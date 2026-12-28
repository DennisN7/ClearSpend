import pandas as pd
import plotly.express as px
import streamlit as st

from analysis import clean, find_anomalies, summarise
from report import build_pdf

st.set_page_config(page_title="Procurement Review", layout="wide")
st.title("Procurement Review")
st.write("Upload your procurement file to see where the money goes and what to check.")

file = st.file_uploader("Excel or CSV file", type=["csv", "xlsx"])
sample = st.toggle("Use the sample data (Tana Ridge Water, a fictional utility)", value=file is None,
                   disabled=file is not None)
if file is None and not sample:
    st.info("Upload a file with these columns: date, supplier, department, invoice_number, "
            "amount_kes, approval_reference. A category column is optional.")
    st.stop()

name = st.text_input("Organisation name",
                     "Tana Ridge Water and Sewerage Company (fictional)" if file is None else "Our organisation")
try:
    if file is None:
        raw = pd.read_csv("sample_procurement.csv", dtype={"invoice_number": str, "approval_reference": str})
    else:
        read = pd.read_csv if file.name.lower().endswith(".csv") else pd.read_excel
        raw = read(file, dtype=str)
    df, rejected = clean(raw)
except Exception as error:
    st.error(f"Could not read the file. {error}")
    st.stop()

if rejected:
    st.warning(f"{rejected} rows were left out: invalid date or supplier, or an amount that is not above zero.")

flags = find_anomalies(df)
s = summarise(df, flags)

for col, (label, value) in zip(st.columns(4), [
        ("Total spent", f"KES {s['total'] / 1e6:,.1f}M"), ("Transactions", f"{s['count']:,}"),
        ("To investigate", f"{s['flagged_count']:,}"), ("Value to investigate", f"KES {s['flagged_value'] / 1e6:,.1f}M")]):
    col.metric(label, value)

spending, checks, export = st.tabs(["Spending", "Items to check", "Report"])


def bar(frame, column, title):
    fig = px.bar(frame, x="amount_kes", y=column, orientation="h", title=title,
                 labels={"amount_kes": "KES", column: ""}, color_discrete_sequence=["#1456F0"])
    fig.update_yaxes(autorange="reversed")
    st.plotly_chart(fig, width="stretch")


with spending:
    st.write(f"The five largest suppliers receive **{s['top5_share']:.0f}%** of all spending.")
    left, right = st.columns(2)
    with left:
        bar(s["suppliers"].head(10), "supplier", "Who receives the most")
    with right:
        bar(s["departments"], "department", "Which departments spend the most")
    fig = px.line(s["monthly"], x="month", y="amount_kes", markers=True, title="Spending by month",
                  labels={"amount_kes": "KES", "month": ""})
    fig.update_xaxes(type="category")
    fig.update_yaxes(rangemode="tozero")
    st.plotly_chart(fig, width="stretch")

with checks:
    st.caption("A flag means someone should check the documents. It does not prove wrongdoing.")
    for check, count, value, meaning, action in s["checks"]:
        with st.expander(f"{check}: {count} transactions, KES {value:,.0f}"):
            st.write(f"{meaning} **What to do:** {action}")
            hit = flags[flags.reasons.str.split("; ").apply(lambda r: check in r)]
            st.dataframe(hit[["date", "supplier", "department", "invoice_number", "amount_kes", "reasons"]],
                         hide_index=True, width="stretch",
                         column_config={"date": st.column_config.DateColumn("date")})
    if not s["checks"]:
        st.success("No transactions were flagged.")

with export:
    st.write("A summary for management, with findings, recommendations and every flagged transaction.")
    st.download_button("Download PDF report", build_pdf(name, df, flags, s),
                       "procurement_review.pdf", "application/pdf")
