"""Generate a polished, reproducible report and one-page CFO memo from verified outputs."""
from pathlib import Path
import json
from xml.sax.saxutils import escape
import pandas as pd
from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.pagesizes import A4
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak, KeepTogether
from reportlab.lib.units import mm

ROOT=Path(__file__).resolve().parents[1];R=ROOT/"reports"
NAVY=colors.HexColor("#15243A");BLUE=colors.HexColor("#2454A4");TEAL=colors.HexColor("#087C70")
LIGHT=colors.HexColor("#EAF1F8");GRAY=colors.HexColor("#44546A");RED=colors.HexColor("#B23242")
style=getSampleStyleSheet()
style.add(ParagraphStyle(name="ReportTitle",fontName="Helvetica-Bold",fontSize=27,leading=31,textColor=NAVY,spaceAfter=12))
style.add(ParagraphStyle(name="SubHead",fontName="Helvetica-Bold",fontSize=17,leading=21,textColor=BLUE,spaceAfter=10,spaceBefore=7))
style.add(ParagraphStyle(name="BodyX",fontName="Helvetica",fontSize=10,leading=14,textColor=NAVY,spaceAfter=8))
style.add(ParagraphStyle(name="SmallX",fontName="Helvetica",fontSize=8.4,leading=11,textColor=NAVY,spaceAfter=4))
style.add(ParagraphStyle(name="CellX",fontName="Helvetica",fontSize=8.2,leading=10.2,textColor=NAVY))
style.add(ParagraphStyle(name="HeaderX",fontName="Helvetica-Bold",fontSize=8.5,leading=11,textColor=colors.white))
style.add(ParagraphStyle(name="CodeX",fontName="Courier",fontSize=7.8,leading=10,textColor=NAVY,spaceAfter=6,wordWrap="CJK"))
def P(text,sty="BodyX"):return Paragraph(text,style[sty])
def H(text):return P(text,"SubHead")
def T(text):return P(text,"ReportTitle")
def tab(headers,rows,widths):
    vals=[[P(escape(str(x)),"HeaderX") for x in headers]]+[[P(escape(str(x)),"CellX") for x in r] for r in rows]
    t=Table(vals,colWidths=widths,repeatRows=1,hAlign="LEFT")
    t.setStyle(TableStyle([("BACKGROUND",(0,0),(-1,0),NAVY),("VALIGN",(0,0),(-1,-1),"TOP"),
        ("ROWBACKGROUNDS",(0,1),(-1,-1),[colors.white,LIGHT]),("LEFTPADDING",(0,0),(-1,-1),7),
        ("RIGHTPADDING",(0,0),(-1,-1),7),("TOPPADDING",(0,0),(-1,-1),6),("BOTTOMPADDING",(0,0),(-1,-1),6),
        ("LINEBELOW",(0,-1),(-1,-1),0.5,colors.HexColor("#BCCAD9"))]))
    return t
def f(x):return f"{float(x):,.2f}"
def pval(x):return f"{x:.2e}" if x>=1e-300 and x<.001 else ("< 1e-300" if x<1e-300 else f"{x:.3f}")
def footer(canvas,doc):
    canvas.saveState()
    w,h=A4
    canvas.setStrokeColor(colors.HexColor("#CFD8E4"));canvas.line(38,38,w-38,38)
    canvas.setFont("Helvetica",8);canvas.setFillColor(GRAY);canvas.drawString(38,25,"ZIP PTO / NIGHT OWL  |  Analysis of supplied v1.1 data".replace("ZIP PTO","ZIPPTO"))
    canvas.drawRightString(w-38,25,f"{doc.page}")
    canvas.restoreState()
def build(path,story):
    d=SimpleDocTemplate(str(path),pagesize=A4,rightMargin=38,leftMargin=38,topMargin=38,bottomMargin=49,title="Zippto Night Owl")
    d.build(story,onFirstPage=footer,onLaterPages=footer)

def make_reports():
    summary=json.loads((R/"summary.json").read_text())
    band=pd.read_csv(R/"city_band_economics.csv")
    ab=pd.read_csv(R/"experiment_results.csv")
    w=pd.read_csv(R/"experiment_weekly.csv")
    balance=pd.read_csv(R/"randomization_checks.csv")
    audit=pd.read_csv(R/"data_quality_audit.csv")
    answers=pd.read_csv(R/"zippto_answer_table.csv")
    behavior=pd.read_csv(R/"daytime_behavior.csv")
    forecast=pd.read_csv(R/"forecast.csv")
    night=band[band.hour_band.eq("Night")].sum(numeric_only=True)
    day=band[band.hour_band.eq("Day")].sum(numeric_only=True)
    loss=-night.contribution_margin
    cfo=[
      P("DECISION MEMO  /  CFO","SmallX"),T("Keep the night pilot lean; stop universal free delivery"),
      P("To: CFO and Growth Leadership  |  From: Analytics  |  Eight-week launch window: 28 Sep - 22 Nov 2026"),
      H("Decision"),
      P("Do not expand the current midnight-to-4 AM operating model. Keep a tightly controlled pilot in Bengaluru and Mumbai while testing reduced store coverage and targeted incentives. Review Gurugram and Hyderabad for consolidation or suspension. Do not continue blanket free delivery without incremental margin evidence."),
      tab(["Night contribution","Repeat adoption","Frequency uplift"],[[f"INR {-loss:,.0f} total\nINR {-loss/night.orders:.2f}/order","85.72% of night customers placed 2+ night orders","+14.85% orders/assigned user; week 16 approximately flat"]],[172,172,172]),
      H("Three pieces of evidence"),
      P("<b>1. Economics:</b> 29,343 night orders lost INR 6.32 lakh; all four cities are loss-making. Day orders earned INR 97.17/order. Fixed overhead alone was INR 20.61 lakh across 896 store-nights."),
      P("<b>2. Growth:</b> 7,687 of 8,968 night customers ordered again; this is adoption, not proof of long-term retention or incremental daytime demand. Night AOV is lower and refund rate higher than day."),
      P("<b>3. Experiment:</b> Free delivery increased orders/user by 0.0966 (95% CI 0.0670 to 0.1262), but reduced variable margin/user by INR 12.48 (95% CI -14.16 to -10.80). The lift declined from 36.57% in week 9 to approximately zero in week 16."),
      H("Risks and decision gates"),
      P("Eight weeks may not capture mature demand or seasonality; delivery coverage changes may affect service and customer retention. Shared fixed costs are allocations, not causal treatment costs. Run a randomized targeted offer test and store consolidation pilot; require non-negative contribution at city level, no material on-time deterioration, and positive incremental variable margin/customer before scaling."),
      P("<b>Source:</b> supplied Zippto Night Owl v1.1, delivered-only cleaned records; cost-sheet revenue convention; SQL and experiment files in repository.","SmallX")
    ]
    build(R/"cfo_memo.pdf",list(cfo))
    story=list(cfo)+[PageBreak(),T("Data quality and definitions"),
      P("Night = 00:00 to before 04:00 IST. Launch = 28 Sep 2026 at midnight IST; data ends 22 Nov. Cleaned delivered orders only. Negative refunds are linked by original ID, not counted as additional orders."),
      tab(["Issue","Rows affected","Before","After","Fix"],[[x.issue,int(x.rows_affected),int(x.rows_before) if pd.notna(x.rows_before) else "-",int(x.rows_after) if pd.notna(x.rows_after) else "-",x.fix] for x in audit.itertuples(index=False)],[116,60,58,58,224]),
      Spacer(1,8),P("<b>Reconciliation:</b> 340,249 - 3,702 duplicates - 900 test orders - 10,005 refund records - 8,661 cancelled = 316,981 delivered orders. Refund records contribute to refund sums. Normalized duplicate fields, store master, timestamps, dimensions and refund-parent links validated."),
      PageBreak(),T("Unit economics"),
      P("Net GMV = gross GMV - refunds. Cost sheet: net revenue = 0.22 x (gross GMV - discounts) + fee. Margin = net revenue - rider - packaging - all applicable night store costs. This specified revenue rule is not refund-adjusted; the separate refund-adjusted sensitivity is lower."),
      tab(["Metric","Day","Night"],[[label,f(day[k]),f(night[k])] for k,label in [("orders","Delivered orders"),("gross_gmv","Gross GMV (INR)"),("refunds","Refunded GMV (INR)"),("net_gmv","Net GMV (INR)"),("discounts","Discounts (INR)"),("delivery_fees","Delivery fees (INR)"),("net_revenue","Net revenue (INR)"),("rider_cost","Rider cost (INR)"),("packaging_cost","Packaging (INR)"),("store_cost","Store operating cost (INR)"),("contribution_margin","Contribution (INR)")]]+[
           ["Margin / order (INR)",f(day.contribution_margin/day.orders),f(night.contribution_margin/night.orders)]],[194,161,161]),
      Spacer(1,9),H("Night margin by city"),
      tab(["City","Orders","Net revenue","Fixed cost","Margin/order"],[[r.city,int(r.orders),f(r.net_revenue),f(r.store_cost),f(r.margin_per_order)] for r in band[band.hour_band.eq("Night")].sort_values("margin_per_order",ascending=False).itertuples()],[108,68,116,112,112]),
      P("16 eligible stores x 56 nights x INR 2,300 = INR 2,060,800. Full calendar includes zero-order store-nights (observed: 0). Night variable margin is positive before overhead; the break-even problem is fixed-cost utilization."),
      P(f"Refund-adjusted sensitivity, if refunds lower goods revenue by 22% of refunded GMV: night margin/order INR {(night.contribution_margin-.22*night.refunds)/night.orders:.2f} versus specified INR {night.contribution_margin/night.orders:.2f}. This is a scenario, not the official answer.","SmallX"),
      PageBreak(),T("Experiment readout"),
      P("Randomization unit = assigned customer. Intent-to-treat: all 42,000 users, including zero night orders. Differences are free delivery minus control; confidence intervals are 95%, unadjusted exploratory tests."),
      H("Randomization checks"),
      tab(["Check","Free","Control","p-value"],[[x.check,f(x.free_delivery),f(x.control),pval(x.p_value)] for x in balance.itertuples(index=False)],[250,89,89,88]),
      P("50/50 assignment, city balance and prelaunch order count show no clear imbalance; this is not proof of perfect randomization. Prelaunch standardized mean difference = -0.0021."),
      H("Effects and uncertainty"),
      tab(["Metric","Free","Control","Difference","95% CI","p-value"],[[x.metric,f(x.free_delivery),f(x.control),f(x.difference),f"{x.ci_low:.3f} to {x.ci_high:.3f}",pval(x.p_value)] for x in ab.itertuples(index=False)],[155,62,61,65,104,69]),
      P("Conversion values above are fractions (21.53% vs 21.18%; +0.35 percentage points, CI -0.43 to +1.14 pp). Frequency is statistically clear; conversion and AOV are not. User-level Welch tests for user metrics; delta-method ratio influence functions clustered by customer for per-order AOV and margin. The allocated store cost is not causal; variable contribution/user better isolates incremental economics."),
      P("The experimental treatment increases volume while eroding margin; recommend testing narrower offers instead of blanket subsidy."),
      PageBreak(),T("Novelty, behaviour and forecast"),
      tab(["Week","Free orders/user","Control orders/user","Lift (%)","p-value"],[[int(x.week),f"{x.free_delivery:.4f}",f"{x.control:.4f}",f(x.lift_pct),pval(x.p_value)] for x in w.itertuples(index=False)],[62,120,120,100,114]),
      P("Week 9 lift: 36.57%; week 16: -0.03%. Paired per-user late (weeks 13-16) minus early (weeks 9-12) average weekly orders compared between arms: change in treatment effect = -0.0119 orders/user/week (95% CI -0.0159 to -0.0079, p=5.47e-09). Supports a fading novelty effect; multiple weekly tests are descriptive."),
      H("Bonus: daytime behaviour"),
      tab(["Cohort","Customers","Day orders/user after launch","Prelaunch orders/user"],[[("Night customer" if x.night_user else "No night orders"),int(x.users),f"{x.day_orders_per_user:.4f}",f"{x.prelaunch_orders_per_user:.4f}"] for x in behavior.itertuples(index=False)],[128,82,153,153]),
      P("Night users have essentially the same daytime frequency. This is observational selection, not proof that night use changes daytime behaviour. Randomized daytime order effect is small and not statistically clear."),
      H("Bonus: four-week demand forecast"),
      tab(["Week","Forecast orders","Low scenario","High scenario"],[[int(x.week),int(x.forecast_orders),int(x.low_scenario),int(x.high_scenario)] for x in forecast.itertuples(index=False)],[129]*4),
      P("Baseline: mean of latest four weeks; held out weeks 15-16 using training weeks 9-14, MAE 79 orders. Range is baseline +/- holdout MAE, not a probabilistic interval. Eight weeks cannot support credible long-horizon seasonal modeling."),
      PageBreak(),T("AI judgment and reproducibility"),
      P("AI assisted in generating candidate cleaning logic, SQL, experimental methods and dashboard code. Every numeric answer was cross-checked against an independent Pandas computation and SQL queries."),
      P("<b>Specific error:</b> an early city mapping omitted trim(), missing 20,665 raw labels with trailing spaces. The initial count 81,694 was replaced with 102,359 after comparing to store master data. Final code trims, normalizes aliases and asserts store-city agreement."),
      P("<b>Checks:</b> duplicate business fields agree after normalization; all refund parents exist; all customer assignments match; row reconciliation; hourly rider and calendar overhead checks; exported dashboard totals reconcile with SQL."),
      P("<b>Dashboard:</b> public aggregate tables contain no order or customer IDs. Filters are city, band, week and experiment group; KPIs include volume, net GMV, gross AOV, margin, repeat and on-time. Exact repeat is calculated before aggregation at every supported filter combination. Store/hour drill-down and SQL answer explorer included."),
      P("<b>Reproduce:</b> place supplied files in data/raw, install requirements, run python run_all.py, python -m pytest -q, and python -m streamlit run app.py. Inspect dashboard and publish only permitted aggregate outputs. Public links must be verified separately by the submitter."),
      P("<b>Limitations:</b> cost sheet is an accounting model, not total corporate profit; refund-adjusted revenue is not specified. No rider idle time, retention beyond week 16, operational shocks or additional marketing cost. Unadjusted experiment CIs; shared store costs cannot be interpreted causally. Dashboard deployment must be tested separately."),
      H("12-question answer table"),
      P("The following pages pair each actual SQL result with its query. Source tables are built by src/analysis.py from the supplied raw files.")
    ]
    human={
      1:"316,981", 2:"1 Bengaluru INR 32,123,771.74; 2 Mumbai INR 29,164,027.49; 3 Gurugram INR 17,017,372.66; 4 Hyderabad INR 16,815,852.52",
      3:"16.8904%",4:"Night INR 475.08; day INR 575.30",5:"Night 80.3122%; day 66.5840%",
      6:"Night -INR 21.52 (29,343); day +INR 97.17 (144,383)",7:"Hyderabad -INR 52.14/order",
      8:"85.7159% (7,687 / 8,968)",9:"Night 2.7188%; day 1.8104%",10:"3,702",11:"102,224",
      12:"Free 0.746706 (15,754/21,098); control 0.650129 (13,589/20,902); lift +14.8550%"
    }
    for n,sub in [(1,[1,2,3,4]),(5,[5,6,7,8]),(9,[9,10,11,12])]:
        story+=[PageBreak(),T(f"Answers {n}-{n+3} | SQL evidence")]
        for row in answers[answers.question.isin(sub)].itertuples(index=False):
            story += [KeepTogether([P(f"<b>Q{row.question}. {escape(row.question_text)}</b>"),
                   P("<b>Answer:</b> "+escape(human[row.question])),
                   P(escape(row.query).replace("\n","<br/>"),"CodeX"),Spacer(1,6)])]
    build(R/"final_report.pdf",story)

if __name__=="__main__":make_reports()