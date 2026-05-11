import pandas as pd
import plotly.express as px
import streamlit as st

st.set_page_config(page_title="Weekly Job Dashboard", layout="wide")
st.title("Weekly Job Performance Dashboard")
st.caption("Upload a CSV/Excel export with weekly job metrics to track profitability and labor efficiency.")

REQUIRED_COLUMNS = [
    "Week Ending",
    "Job Number",
    "Job Desc",
    "CSM",
    "Paid Reg Hours",
    "Billed Reg Hours",
    "Contract Reg Hours",
    "Non Bill Reg Hours",
    "Paid OT",
    "Billed OT",
    "Non Billed OT Hours",
    "Real OT",
    "Revenue",
    "PayRoll",
]


def safe_divide(a: pd.Series, b: pd.Series) -> pd.Series:
    return a.div(b.where(b != 0))


def load_data(uploaded_file):
    if uploaded_file.name.lower().endswith(".csv"):
        df = pd.read_csv(uploaded_file)
    else:
        df = pd.read_excel(uploaded_file)

    missing = [c for c in REQUIRED_COLUMNS if c not in df.columns]
    if missing:
        st.error(f"Missing required columns: {', '.join(missing)}")
        st.stop()

    df["Week Ending"] = pd.to_datetime(df["Week Ending"], errors="coerce")
    if df["Week Ending"].isna().any():
        st.warning("Some 'Week Ending' values could not be parsed and were dropped.")
        df = df.dropna(subset=["Week Ending"])

    numeric_cols = [
        c for c in REQUIRED_COLUMNS if c not in {"Week Ending", "Job Number", "Job Desc", "CSM"}
    ]
    for c in numeric_cols:
        df[c] = pd.to_numeric(df[c], errors="coerce").fillna(0)

    df["Total Hours Paid"] = df["Paid Reg Hours"] + df["Paid OT"]
    df["Total Hours Billed"] = df["Billed Reg Hours"] + df["Billed OT"]
    df["Total Hours Contracted"] = df["Contract Reg Hours"] + df["Real OT"]
    df["Non Billed Total Hours"] = df["Non Bill Reg Hours"] + df["Non Billed OT Hours"]
    df["GP Dollars"] = df["Revenue"] - df["PayRoll"]

    df["DL%"] = safe_divide(df["PayRoll"], df["Revenue"])
    df["GP %"] = safe_divide(df["GP Dollars"], df["Revenue"])
    df["Non Bill %"] = safe_divide(df["Non Billed Total Hours"], df["Total Hours Paid"])
    df["TOT paid hrs vs Billed"] = safe_divide(df["Total Hours Paid"], df["Total Hours Billed"])
    df["TOT Contract hrs Vs Billed"] = safe_divide(df["Total Hours Contracted"], df["Total Hours Billed"])

    return df


def kpi(current: float, prev: float, pct: bool = False):
    if pd.isna(prev):
        return current, "n/a"
    delta = current - prev
    if pct:
        return current, f"{delta:+.2%} WoW"
    return current, f"{delta:+,.2f} WoW"


def style_by_range(value: float, low: float, mid: float) -> str:
    if pd.isna(value):
        return ""
    if value < low:
        return "background-color: #f8d7da"
    if value < mid:
        return "background-color: #fff3cd"
    return "background-color: #d4edda"


def style_above(value: float, threshold: float) -> str:
    if pd.isna(value):
        return ""
    return "background-color: #f8d7da" if value > threshold else ""


uploaded = st.file_uploader("Upload weekly job data", type=["csv", "xlsx", "xls"])
if not uploaded:
    st.info("Upload a file to render the dashboard.")
    st.stop()

df = load_data(uploaded)
min_week, max_week = df["Week Ending"].min(), df["Week Ending"].max()

with st.sidebar:
    st.header("Filters")
    selected_weeks = st.date_input(
        "Week Ending Range",
        value=(min_week.date(), max_week.date()),
        min_value=min_week.date(),
        max_value=max_week.date(),
    )
    selected_csm = st.multiselect("CSM", sorted(df["CSM"].dropna().unique()))
    selected_jobs = st.multiselect("Job Number", sorted(df["Job Number"].dropna().unique()))

    st.header("Alert Thresholds")
    gp_low = st.slider("GP% Red below", min_value=0.0, max_value=1.0, value=0.20, step=0.01)
    gp_mid = st.slider("GP% Yellow below", min_value=0.0, max_value=1.0, value=0.30, step=0.01)
    non_bill_limit = st.slider("Non Bill % Red above", min_value=0.0, max_value=1.0, value=0.15, step=0.01)
    paid_vs_billed_limit = st.slider("Paid/Billed Red above", min_value=0.5, max_value=2.0, value=1.05, step=0.01)
    contract_vs_billed_limit = st.slider("Contract/Billed Red above", min_value=0.5, max_value=2.0, value=1.00, step=0.01)

filtered = df.copy()
if isinstance(selected_weeks, tuple) and len(selected_weeks) == 2:
    start_date, end_date = pd.to_datetime(selected_weeks[0]), pd.to_datetime(selected_weeks[1])
    filtered = filtered[(filtered["Week Ending"] >= start_date) & (filtered["Week Ending"] <= end_date)]
if selected_csm:
    filtered = filtered[filtered["CSM"].isin(selected_csm)]
if selected_jobs:
    filtered = filtered[filtered["Job Number"].isin(selected_jobs)]

if filtered.empty:
    st.warning("No data available for selected filters.")
    st.stop()

weekly = filtered.groupby("Week Ending", as_index=False).sum(numeric_only=True).sort_values("Week Ending")
weekly["GP %"] = safe_divide(weekly["GP Dollars"], weekly["Revenue"])
weekly["DL%"] = safe_divide(weekly["PayRoll"], weekly["Revenue"])
weekly["Non Bill %"] = safe_divide(weekly["Non Billed Total Hours"], weekly["Total Hours Paid"])

latest = weekly.iloc[-1]
prev = weekly.iloc[-2] if len(weekly) > 1 else pd.Series(dtype="float64")

r1 = st.columns(5)
r1[0].metric("Revenue", f"${latest['Revenue']:,.0f}", kpi(latest["Revenue"], prev.get("Revenue", pd.NA))[1])
r1[1].metric("Payroll", f"${latest['PayRoll']:,.0f}", kpi(latest["PayRoll"], prev.get("PayRoll", pd.NA))[1])
r1[2].metric("GP Dollars", f"${latest['GP Dollars']:,.0f}", kpi(latest["GP Dollars"], prev.get("GP Dollars", pd.NA))[1])
r1[3].metric("GP %", f"{latest['GP %']:.1%}", kpi(latest["GP %"], prev.get("GP %", pd.NA), pct=True)[1])
r1[4].metric("DL%", f"{latest['DL%']:.1%}", kpi(latest["DL%"], prev.get("DL%", pd.NA), pct=True)[1])

r2 = st.columns(4)
r2[0].metric("Total Hours Paid", f"{latest['Total Hours Paid']:,.1f}", kpi(latest["Total Hours Paid"], prev.get("Total Hours Paid", pd.NA))[1])
r2[1].metric("Total Hours Billed", f"{latest['Total Hours Billed']:,.1f}", kpi(latest["Total Hours Billed"], prev.get("Total Hours Billed", pd.NA))[1])
r2[2].metric("Non-Billed Total Hours", f"{latest['Non Billed Total Hours']:,.1f}", kpi(latest["Non Billed Total Hours"], prev.get("Non Billed Total Hours", pd.NA))[1])
r2[3].metric("Non Bill %", f"{latest['Non Bill %']:.1%}", kpi(latest["Non Bill %"], prev.get("Non Bill %", pd.NA), pct=True)[1])

c1, c2 = st.columns(2)
with c1:
    fig = px.line(weekly, x="Week Ending", y=["Revenue", "PayRoll", "GP Dollars"], markers=True, title="Weekly Revenue / Payroll / GP")
    st.plotly_chart(fig, use_container_width=True)
with c2:
    fig = px.line(weekly, x="Week Ending", y=["GP %", "DL%", "Non Bill %"], markers=True, title="Weekly Ratio Trends")
    st.plotly_chart(fig, use_container_width=True)

c3, c4 = st.columns(2)
with c3:
    fig = px.line(weekly, x="Week Ending", y=["Total Hours Paid", "Total Hours Billed", "Total Hours Contracted"], markers=True, title="Paid vs Billed vs Contract Hours")
    st.plotly_chart(fig, use_container_width=True)
with c4:
    latest_jobs = filtered.groupby(["Job Number", "Job Desc", "CSM"], as_index=False).sum(numeric_only=True)
    latest_jobs["GP %"] = safe_divide(latest_jobs["GP Dollars"], latest_jobs["Revenue"])
    top_rev = latest_jobs.nlargest(10, "Revenue")
    fig = px.bar(top_rev, x="Job Number", y="Revenue", color="CSM", hover_data=["Job Desc", "GP %"], title="Top 10 Jobs by Revenue")
    st.plotly_chart(fig, use_container_width=True)

st.subheader("Job Detail")
detail = filtered.groupby(["Week Ending", "Job Number", "Job Desc", "CSM"], as_index=False).sum(numeric_only=True)
detail["DL%"] = safe_divide(detail["PayRoll"], detail["Revenue"])
detail["GP %"] = safe_divide(detail["GP Dollars"], detail["Revenue"])
detail["Non Bill %"] = safe_divide(detail["Non Billed Total Hours"], detail["Total Hours Paid"])
detail["TOT paid hrs vs Billed"] = safe_divide(detail["Total Hours Paid"], detail["Total Hours Billed"])
detail["TOT Contract hrs Vs Billed"] = safe_divide(detail["Total Hours Contracted"], detail["Total Hours Billed"])

show_cols = [
    "Week Ending", "Job Number", "Job Desc", "CSM", "Revenue", "PayRoll", "GP Dollars", "GP %", "DL%",
    "Total Hours Paid", "Total Hours Billed", "Total Hours Contracted", "Non Billed Total Hours", "Non Bill %",
    "TOT paid hrs vs Billed", "TOT Contract hrs Vs Billed",
]
display_df = detail[show_cols].sort_values(["Week Ending", "Revenue"], ascending=[False, False]).copy()

end_stamp = pd.to_datetime(display_df["Week Ending"].max()).strftime("%Y%m%d")
st.download_button(
    "Download filtered snapshot (CSV)",
    data=display_df.to_csv(index=False).encode("utf-8"),
    file_name=f"weekly_job_snapshot_{end_stamp}.csv",
    mime="text/csv",
)

styled = display_df.style.format(
    {
        "Revenue": "${:,.0f}",
        "PayRoll": "${:,.0f}",
        "GP Dollars": "${:,.0f}",
        "GP %": "{:.1%}",
        "DL%": "{:.1%}",
        "Non Bill %": "{:.1%}",
        "TOT paid hrs vs Billed": "{:.2f}",
        "TOT Contract hrs Vs Billed": "{:.2f}",
    }
)
styled = styled.applymap(lambda v: style_by_range(v, gp_low, gp_mid), subset=["GP %"])
styled = styled.applymap(lambda v: style_above(v, non_bill_limit), subset=["Non Bill %"])
styled = styled.applymap(lambda v: style_above(v, paid_vs_billed_limit), subset=["TOT paid hrs vs Billed"])
styled = styled.applymap(lambda v: style_above(v, contract_vs_billed_limit), subset=["TOT Contract hrs Vs Billed"])

st.dataframe(styled, use_container_width=True)
