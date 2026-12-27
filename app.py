"""Public dashboard: reads only aggregate CSVs, no private order data."""
from pathlib import Path
import json
import pandas as pd
import streamlit as st
import plotly.express as px

ROOT=Path(__file__).resolve().parent
DATA=ROOT/"data/dashboard"
REPORT=ROOT/"reports"
st.set_page_config(page_title="Zippto | Night Owl",page_icon="🌙",layout="wide")
st.markdown("""<style>
[data-testid="stMetric"]{background:#17243A;border:1px solid #33445B;border-radius:12px;padding:16px}
[data-testid="stMetricLabel"],[data-testid="stMetricValue"]{color:#F1F5F9}
.block-container{padding-top:2rem;max-width:1450px}
</style>""",unsafe_allow_html=True)

@st.cache_data
def load():
    return (pd.read_csv(DATA/"metric_cube.csv",dtype={"week_number":str}),
            pd.read_csv(DATA/"hourly_aggregates.csv",dtype={"week_number":str}))
cube,hourly=load()
st.title("Zippto | Night Owl")
st.caption("Launch-to-date performance • 28 Sep–22 Nov 2026 • IST • Delivered orders only")
with st.sidebar:
    st.header("Filters")
    city=st.selectbox("City",["All"]+sorted(hourly.city.unique().tolist()))
    band=st.selectbox("Hour band",["All","Night","Day"])
    week=st.selectbox("Week",["All"]+sorted(hourly.week_number.unique().tolist(),key=int),
                      format_func=lambda w: w if w=="All" else f"Week {w}")
    group=st.selectbox("Experiment group",["All","free_delivery","control"],
                       format_func=lambda g:g.replace("_"," ").title())
selection={"city":city,"hour_band":band,"week_number":week,"experiment_group":group}
sel=cube.copy(); detail=hourly.copy()
for key,value in selection.items():
    sel=sel[sel[key].eq(value)]
    if value!="All":detail=detail[detail[key].eq(value)]
if sel.empty:
    st.warning("No delivered orders for this selection.");st.stop()
r=sel.iloc[0]; n=r.orders
money=lambda x:f"₹{x:,.2f}"
m1,m2,m3=st.columns(3)
m1.metric("Delivered orders",f"{n:,.0f}")
m2.metric("Net GMV",money(r.net_gmv))
m3.metric("AOV • gross GMV",money(r.gmv/n))
m4,m5,m6=st.columns(3)
m4.metric("Contribution / order",money(r.margin/n))
m5.metric("Repeat customer rate",f"{100*r.repeat_customers/r.customers:.2f}%")
m6.metric("On-time delivery",f"{100*r.on_time/n:.2f}%")
st.caption("Repeat = customers with 2+ delivered orders within the selected cohort / customers with ≥1. "
           "Night-only selection matches Q8. Shared store-night costs allocated by order count.")
overview, exp, drill, forecast, answers=st.tabs(["Performance","Experiment","Store drill-down","Forecast","Answer explorer"])
with overview:
    c1,c2=st.columns(2)
    citysum=detail.groupby(["city","hour_band"],as_index=False).agg(orders=("orders","sum"),margin=("margin","sum"))
    citysum["margin_per_order"]=citysum.margin/citysum.orders
    c1.plotly_chart(px.bar(citysum,x="city",y="margin_per_order",color="hour_band",barmode="group",
          title="Contribution margin per order by city",labels={"margin_per_order":"INR/order","hour_band":"Band"},
          color_discrete_map={"Day":"#2BAE91","Night":"#8B8BF5"}),use_container_width=True)
    weektrend=detail.groupby(["week_number","hour_band"],as_index=False).orders.sum()
    c2.plotly_chart(px.line(weektrend,x="week_number",y="orders",color="hour_band",markers=True,
                            title="Delivered orders by week",color_discrete_map={"Day":"#2BAE91","Night":"#8B8BF5"}),use_container_width=True)
    hours=detail.groupby("hour",as_index=False).agg(orders=("orders","sum"),margin=("margin","sum"))
    hours["margin_per_order"]=hours.margin/hours.orders
    c3,c4=st.columns(2)
    c3.plotly_chart(px.bar(hours,x="hour",y="orders",title="Order volume by IST hour",color_discrete_sequence=["#6A8DF3"]),use_container_width=True)
    c4.plotly_chart(px.bar(hours,x="hour",y="margin_per_order",title="Margin per order by IST hour",
                          labels={"margin_per_order":"INR/order"},color_discrete_sequence=["#8B8BF5"]),use_container_width=True)
with exp:
    st.subheader("Randomized experiment • all assigned users")
    st.caption("This tab uses the full eight-week assigned cohort (not sidebar filters), including users with zero orders.")
    ab=pd.read_csv(REPORT/"experiment_results.csv")
    w=pd.read_csv(REPORT/"experiment_weekly.csv")
    st.dataframe(ab,hide_index=True,use_container_width=True)
    st.plotly_chart(px.line(w,x="week",y=["free_delivery","control"],markers=True,
        title="Night orders per assigned user by week",labels={"value":"Orders per user","variable":"Arm"}),use_container_width=True)
    st.dataframe(pd.read_csv(REPORT/"randomization_checks.csv"),hide_index=True,use_container_width=True)
    st.info("Frequency increases overall, but the week-16 lift is approximately zero. AOV and conversion effects are not statistically clear. Allocated margin is descriptive; variable margin/user better measures incremental economics.")
with drill:
    st.subheader("Store and hour drill-down")
    ids=sorted(detail.store_id.unique().tolist())
    store=st.selectbox("Store",["All"]+ids)
    view=detail if store=="All" else detail[detail.store_id.eq(store)]
    breakdown=view.groupby(["city","store_id","hour"],as_index=False).agg(orders=("orders","sum"),net_gmv=("net_gmv","sum"),margin=("margin","sum"))
    breakdown["margin_per_order"]=breakdown.margin/breakdown.orders
    st.dataframe(breakdown,hide_index=True,use_container_width=True)
    st.download_button("Download filtered store summary",breakdown.to_csv(index=False),"store_summary.csv","text/csv")
with forecast:
    st.subheader("Four-week night demand baseline")
    h=pd.read_csv(REPORT/"weekly_night_history.csv")
    f=pd.read_csv(REPORT/"forecast.csv")
    combined=pd.concat([h.rename(columns={"night_orders":"Orders"}).assign(series="Actual"),
                        f[["week","forecast_orders"]].rename(columns={"forecast_orders":"Orders"}).assign(series="Forecast")])
    st.plotly_chart(px.line(combined,x="week",y="Orders",color="series",markers=True),use_container_width=True)
    st.dataframe(f,hide_index=True)
    st.caption("Recent four-week mean baseline; range is ± holdout MAE, not a probabilistic confidence interval. No holiday, marketing or policy assumptions.")
with answers:
    st.subheader("Ask the data • verified FAQ")
    st.caption("Choose a business question. Answers come from executed SQL, not invented text.")
    a=pd.read_csv(REPORT/"zippto_answer_table.csv")
    q=st.selectbox("Business question",a.question.tolist(),format_func=lambda x:f"Question {x}")
    row=a[a.question.eq(q)].iloc[0]
    st.dataframe(pd.DataFrame(json.loads(row.answer)),hide_index=True,use_container_width=True)
    st.code(row["query"],language="sql")
    st.download_button("Download all answers and queries",a.to_csv(index=False),"zippto_answer_table.csv","text/csv")