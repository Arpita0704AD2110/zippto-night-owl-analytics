"""Reproducible Zippto v1.1 analysis. Run from the repository root."""
from pathlib import Path
import json
import sqlite3
import re
import numpy as np
import pandas as pd
from scipy import stats

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data/raw"
PROCESSED = ROOT / "data/processed"
PUBLIC = ROOT / "data/dashboard"
REPORTS = ROOT / "reports"
LAUNCH = pd.Timestamp("2026-09-28")
END = pd.Timestamp("2026-11-23")
START = pd.Timestamp("2026-08-03")
CITIES = {"bengaluru":"Bengaluru","bangalore":"Bengaluru","blr":"Bengaluru",
          "bombay":"Mumbai","mumbai":"Mumbai","gurgaon":"Gurugram","gurugram":"Gurugram",
          "hyd":"Hyderabad","hyderabad":"Hyderabad"}

def load_data(raw_dir=RAW):
    tables = {name: pd.read_csv(raw_dir / (name + ".csv"))
              for name in ["orders","stores","customers","riders","experiment_assignment","cost_rider_by_hour"]}
    tables["cost"] = json.loads((raw_dir/"cost_sheet.json").read_text())
    return tables

def clean_data(tables):
    raw = tables["orders"]
    o = raw.copy()
    assert o["order_id"].notna().all()
    raw_count = len(o)
    exact = int(o.duplicated().sum())
    dup = int(o.duplicated("order_id").sum())
    o["city_clean"] = o.city.str.strip().str.lower().map(CITIES)
    assert o.city_clean.notna().all()
    alias_count = int(o.city.ne(o.city_clean).sum())
    stores = tables["stores"].set_index("store_id")
    assert o.city_clean.eq(o.store_id.map(stores.city)).all()
    utc = o.created_at.str.endswith("Z")
    assert utc.eq(o.source_system.eq("legacy_pos")).all()
    naive = pd.to_datetime(o.created_at.str.replace("T"," ",regex=False).str.rstrip("Z"),
                           format="%Y-%m-%d %H:%M:%S")
    o["created_at_ist"] = naive + pd.to_timedelta(utc.astype(int)*330,unit="m")
    changed = int((naive.dt.hour.lt(4) != o.created_at_ist.dt.hour.lt(4)).sum())
    launch_changed = int((naive.ge(LAUNCH) != o.created_at_ist.ge(LAUNCH)).sum())
    fields = ["customer_id","store_id","rider_id","city_clean","created_at_ist","status","gmv",
              "discount","delivery_fee","promo_code","promised_minutes","delivered_minutes","is_test"]
    conflicts = o[o.duplicated("order_id",keep=False)].groupby("order_id")[fields].nunique(dropna=False).gt(1).any(axis=1)
    assert not conflicts.any(), "Duplicate IDs disagree after normalization"
    u = o.drop_duplicates("order_id").copy()
    tests = int(u.is_test.sum())
    v = u[~u.is_test].copy()
    refunds = v[v.status.eq("REFUNDED")].copy()
    assert refunds.order_id.str.endswith("-R").all() and refunds.gmv.lt(0).all()
    refunds["parent"] = refunds.order_id.str[:-2]
    refunds["refund_amount"] = -refunds.gmv
    d = v[v.status.eq("DELIVERED")].copy()
    assert refunds.parent.isin(d.order_id).all()
    d["refund_amount"] = d.order_id.map(refunds.groupby("parent").refund_amount.sum()).fillna(0)
    d["net_gmv"] = d.gmv-d.refund_amount
    d["city"] = d.city_clean
    d["promo_code"] = d.promo_code.fillna("NO_PROMO")
    d["order_date"] = d.created_at_ist.dt.normalize()
    d["hour"] = d.created_at_ist.dt.hour
    d["hour_band"] = np.where(d.hour.lt(4),"Night","Day")
    d["since_launch"] = d.created_at_ist.ge(LAUNCH) & d.created_at_ist.lt(END)
    d["week_number"] = ((d.order_date-START).dt.days//7+1).astype(int)
    d["on_time"] = d.delivered_minutes.le(d.promised_minutes)
    a = tables["experiment_assignment"]
    assert a.customer_id.is_unique and a.customer_id.isin(tables["customers"].customer_id).all()
    d = d.merge(a[["customer_id","experiment_group"]],on="customer_id",how="left",validate="many_to_one")
    cancelled = int(v.status.eq("CANCELLED").sum())
    assert raw_count-dup-tests-len(refunds)-cancelled == len(d)
    assert d.order_id.is_unique and d.delivered_minutes.notna().all() and d.experiment_group.notna().all()
    assert d.customer_id.isin(tables["customers"].customer_id).all()
    assert d.store_id.isin(tables["stores"].store_id).all()
    assert d.rider_id.isin(tables["riders"].rider_id).all()
    assert d.gmv.ge(0).all() and d.created_at_ist.ge(START).all() and d.created_at_ist.lt(END).all()
    assert d.status.eq("DELIVERED").all() and not d.is_test.any()
    audit_rows = [
        ("City aliases/case/trailing spaces",raw_count,alias_count,raw_count,"Normalize and validate against store master"),
        ("UTC raw timestamps",raw_count,int(utc.sum()),raw_count,"Add 330 minutes before time classification"),
        ("Night/day labels changed by IST conversion",raw_count,changed,raw_count,"Use normalized timestamps"),
        ("Launch boundary changed by IST conversion",raw_count,launch_changed,raw_count,"Apply launch cutoff to corrected timestamps"),
        ("Duplicate order IDs (all)",raw_count,dup,len(u),f"{exact} exact; {dup-exact} non-identical; verify normalized business fields"),
        ("Unique test records",len(u),tests,len(v),f"Exclude is_test; raw flagged={int(raw.is_test.sum())}"),
        ("Refund rows",len(v),len(refunds),len(v)-len(refunds),"Link -R to original delivered ID; positive refund_amount"),
        ("Cancelled orders",len(v)-len(refunds),cancelled,len(d),"Exclude non-delivered orders"),
        ("Missing promo codes (raw)",raw_count,int(raw.promo_code.isna().sum()),raw_count,"NO_PROMO in delivered data; no row deletion"),
        ("Missing delivered minutes (raw)",raw_count,int(raw.delivered_minutes.isna().sum()),raw_count,"Structural for cancelled/refund records; none missing in cleaned delivered data"),
    ]
    audit = pd.DataFrame(audit_rows,columns=["issue","rows_before","rows_affected","rows_after","fix"])
    return d.drop(columns=["city_clean"]), audit, {"raw_rows":raw_count,"exact_duplicates":exact,"duplicate_ids":dup,
              "raw_utc_rows":int(utc.sum()),"city_rows_fixed":alias_count,"night_class_changed":changed,
              "raw_test_rows":int(raw.is_test.sum()),"unique_tests":tests,"refund_rows":len(refunds),"cancelled":cancelled}

def economics(d,tables):
    c=tables["cost"]
    orders=d.copy()
    orders["net_revenue"]=c["gross_margin_on_goods"]*(orders.gmv-orders.discount)+orders.delivery_fee
    orders["rider_cost"]=orders.hour.map(tables["cost_rider_by_hour"].set_index("hour").rider_cost_per_order)
    orders["packaging_cost"]=c["packaging_cost_per_order"]
    orders["variable_margin"]=orders.net_revenue-orders.rider_cost-orders.packaging_cost
    assert orders.rider_cost.notna().all()
    night = orders[orders.since_launch & orders.hour_band.eq("Night")]
    eligible=tables["stores"][tables["stores"].night_enabled][["store_id","city"]]
    calendar=pd.DataFrame({"order_date":pd.date_range(LAUNCH,END-pd.Timedelta(days=1))})
    store_nights=eligible.merge(calendar,how="cross")
    counts=night.groupby(["store_id","order_date"]).size().rename("night_orders").reset_index()
    store_nights=store_nights.merge(counts,on=["store_id","order_date"],how="left")
    store_nights["night_orders"]=store_nights.night_orders.fillna(0).astype(int)
    store_nights["store_cost"]=c["night_store_cost_per_store_per_night_inr"]
    assert night.store_id.isin(eligible.store_id).all()
    allocation=store_nights[store_nights.night_orders.gt(0)].copy()
    allocation["allocated_store_cost"]=allocation.store_cost/allocation.night_orders
    orders=orders.merge(allocation[["store_id","order_date","allocated_store_cost"]],on=["store_id","order_date"],how="left",validate="many_to_one")
    orders["allocated_store_cost"]=np.where(orders.since_launch & orders.hour_band.eq("Night"),orders.allocated_store_cost.fillna(0),0.)
    orders["contribution_margin"]=orders.variable_margin-orders.allocated_store_cost
    empty=store_nights[store_nights.night_orders.eq(0)].copy()
    assert np.isclose(orders.allocated_store_cost.sum()+empty.store_cost.sum(),store_nights.store_cost.sum())
    # All nights, even if zero orders: join full fixed cost by city, not only observed order days.
    post=orders[orders.since_launch]
    band=post.groupby(["city","hour_band"],as_index=False).agg(orders=("order_id","size"),gross_gmv=("gmv","sum"),
        refunds=("refund_amount","sum"),net_gmv=("net_gmv","sum"),discounts=("discount","sum"),
        delivery_fees=("delivery_fee","sum"),net_revenue=("net_revenue","sum"),rider_cost=("rider_cost","sum"),
        packaging_cost=("packaging_cost","sum"),variable_margin=("variable_margin","sum"),on_time=("on_time","mean"))
    fixed=store_nights.groupby("city").store_cost.sum()
    # Ensure cities with zero orders still enter the night fixed-cost totals.
    full=pd.MultiIndex.from_product([eligible.city.unique(),["Day","Night"]],names=["city","hour_band"]).to_frame(index=False)
    band=full.merge(band,on=["city","hour_band"],how="left").fillna(0)
    band["store_cost"]=np.where(band.hour_band.eq("Night"),band.city.map(fixed),0.)
    band["contribution_margin"]=band.variable_margin-band.store_cost
    band["margin_per_order"]=band.contribution_margin/band.orders.replace(0,np.nan)
    return orders,store_nights,band

QUESTION_TEXT = [
 "Cleaned delivered orders (all 16 weeks)", "Net GMV by city since launch, ranked",
 "Night share of post-launch orders", "Night and day gross AOV", "Night and day on-time percentage",
 "Night/day contribution margin per order including all store-nights", "Worst city by margin per night order",
 "Night customers with 2+ night orders (%)", "Refunded GMV as percentage of GMV by band",
 "Duplicate order rows removed", "Raw UTC timestamp rows",
 "Night orders per assigned user by arm and relative lift"
]

def sql_answers(tables,orders,store_nights,band):
    db=sqlite3.connect(":memory:")
    queries=(ROOT/"sql/zippto_12_questions.sql").read_text()
    tables["orders"].to_sql("raw_orders",db,index=False)
    orders.to_sql("delivered",db,index=False)
    tables["experiment_assignment"].to_sql("experiment_assignment",db,index=False)
    store_nights.to_sql("store_nights",db,index=False)
    band.to_sql("city_band_economics",db,index=False)
    parts=re.split(r"^-- Q(\d+)\s*$",queries,flags=re.M)
    rows=[]
    for idx in range(1,len(parts),2):
        num=int(parts[idx]); query=parts[idx+1].strip()
        results=pd.read_sql_query(query,db)
        rows.append({"question":num,"question_text":QUESTION_TEXT[num-1],"answer":json.dumps(results.astype(object).where(pd.notna(results),None).to_dict("records"),ensure_ascii=False,allow_nan=False),"query":query})
    db.close()
    return pd.DataFrame(rows)

def welch(x,y):
    x=np.asarray(x,float); y=np.asarray(y,float)
    delta=x.mean()-y.mean()
    if np.var(x,ddof=1)+np.var(y,ddof=1)==0:
        return delta,delta,delta,1.0 if delta==0 else 0.0
    test=stats.ttest_ind(x,y,equal_var=False)
    se=np.sqrt(x.var(ddof=1)/len(x)+y.var(ddof=1)/len(y))
    v1=x.var(ddof=1)/len(x);v2=y.var(ddof=1)/len(y)
    df=(v1+v2)**2/(v1*v1/(len(x)-1)+v2*v2/(len(y)-1))
    t=stats.t.ppf(.975,df)
    return delta,delta-t*se,delta+t*se,float(test.pvalue)

def ratio_effect(x,y,number,denom):
    # Delta-method ratio of sums clustered by randomized user. Uses users including zero orders.
    def estimate(data):
        a=data[number].to_numpy(float); b=data[denom].to_numpy(float)
        r=a.mean()/b.mean()
        influence=(a-r*b)/b.mean()
        return r,influence.var(ddof=1)/len(data)
    r1,v1=estimate(x);r0,v0=estimate(y)
    diff=r1-r0; se=np.sqrt(v1+v0)
    p=2*stats.norm.sf(abs(diff)/se) if se else (1. if diff==0 else 0.)
    return r1,r0,diff,diff-1.96*se,diff+1.96*se,p

def ab_analysis(orders,tables):
    a=tables["experiment_assignment"].merge(tables["customers"],on="customer_id",validate="one_to_one")
    a["prelaunch_orders"]=a.customer_id.map(orders[~orders.since_launch].groupby("customer_id").size()).fillna(0)
    post=orders[orders.since_launch]
    n=post[post.hour_band.eq("Night")]
    per=n.groupby("customer_id").agg(night_orders=("order_id","size"),night_gmv=("gmv","sum"),
            night_margin=("contribution_margin","sum"),night_variable_margin=("variable_margin","sum"),
            fees=("delivery_fee","sum"))
    users=a.merge(per,on="customer_id",how="left").fillna({col:0 for col in per.columns})
    users["conversion"]=users.night_orders.gt(0).astype(int)
    users["day_orders"]=users.customer_id.map(post[post.hour_band.eq("Day")].groupby("customer_id").size()).fillna(0)
    f=users[users.experiment_group.eq("free_delivery")];c=users[users.experiment_group.eq("control")]
    alloc=stats.chisquare([len(f),len(c)],[len(users)/2]*2)
    city_table=pd.crosstab(users.city,users.experiment_group)
    city_test=stats.chi2_contingency(city_table)
    delta,lo,hi,p=welch(f.prelaunch_orders,c.prelaunch_orders)
    smd=delta/np.sqrt((f.prelaunch_orders.var()+c.prelaunch_orders.var())/2)
    balance=pd.DataFrame([
        ["Sample ratio mismatch (50/50)",len(f),len(c),float(alloc.pvalue),"Chi-square count test"],
        ["City distribution",len(f),len(c),float(city_test.pvalue),"Chi-square contingency test"],
        ["Pre-launch orders/user",f.prelaunch_orders.mean(),c.prelaunch_orders.mean(),p,f"Welch test; SMD={smd:.4f}"],
    ],columns=["check","free_delivery","control","p_value","method"])
    results=[]
    for col,label in [("conversion","Night conversion (fraction)"),("night_orders","Night orders per assigned user"),
                      ("night_margin","Allocated night margin per assigned user (INR)"),
                      ("night_variable_margin","Variable night margin per assigned user (INR)"),
                      ("day_orders","Day orders per assigned user")]:
        x,y=f[col],c[col]; delta,lo,hi,p=welch(x,y)
        results.append([label,x.mean(),y.mean(),delta,lo,hi,p,"User-level Welch 95% CI"])
    for num,label in [("night_gmv","Night AOV (INR)"),("night_margin","Allocated night margin/order (INR)"),
                      ("night_variable_margin","Variable night margin/order (INR)")]:
        x,y,delta,lo,hi,p=ratio_effect(f,c,num,"night_orders")
        results.append([label,x,y,delta,lo,hi,p,"User-clustered delta method 95% CI"])
    result=pd.DataFrame(results,columns=["metric","free_delivery","control","difference","ci_low","ci_high","p_value","method"])
    weekly=[]
    for week in range(9,17):
        w=n[n.week_number.eq(week)].groupby("customer_id").size()
        x=f.customer_id.map(w).fillna(0);y=c.customer_id.map(w).fillna(0)
        diff,lo,hi,p=welch(x,y)
        weekly.append([week,x.mean(),y.mean(),diff,lo,hi,p,100*(x.mean()/y.mean()-1)])
    weekly=pd.DataFrame(weekly,columns=["week","free_delivery","control","difference","ci_low","ci_high","p_value","lift_pct"])
    # Compare early vs late treatment effect on paired per-user changes, not independent weekly rows.
    w_early=n[n.week_number.between(9,12)].groupby("customer_id").size()
    w_late=n[n.week_number.between(13,16)].groupby("customer_id").size()
    change=lambda g: (g.customer_id.map(w_late).fillna(0)-g.customer_id.map(w_early).fillna(0))/4
    novelty=welch(change(f),change(c))
    behavior=(users.assign(night_user=users.night_orders.gt(0)).groupby("night_user")
              .agg(users=("customer_id","size"),day_orders_per_user=("day_orders","mean"),
                   prelaunch_orders_per_user=("prelaunch_orders","mean")).reset_index())
    return balance,result,weekly,novelty,behavior

def dashboard_data(orders,store_nights):
    post=orders[orders.since_launch].copy()
    # No raw or user identifiers in the public aggregates. Exact repeat is computed before export.
    dims=["city","hour_band","week_number","experiment_group"]
    post["week_number"]=post.week_number.astype(str)
    # zero-order store-nights are additionally charged to city/band/week 'All' group;
    # not attributable to either experimental arm; none exist in the provided data.
    empty=store_nights.loc[store_nights.night_orders.eq(0)].copy()
    if len(empty):
        empty["week_number"]=((empty.order_date-START).dt.days//7+1).astype(str)
    import itertools
    cube=[]
    for mask in itertools.product([False,True],repeat=4):
        keys=[k for k,use in zip(dims,mask) if use]
        # order metrics, and exact distinct/2+ within selected cohort.
        temp=post if keys else post.assign(_all="All")
        group=keys or ["_all"]
        summary=temp.groupby(group,observed=True).agg(orders=("order_id","size"),gmv=("gmv","sum"),net_gmv=("net_gmv","sum"),
                 refund=("refund_amount","sum"),margin=("contribution_margin","sum"),on_time=("on_time","sum")).reset_index()
        cust=temp.groupby(group+["customer_id"],observed=True).size().rename("customer_orders").reset_index()
        cust["repeat"]=cust.customer_orders.ge(2)
        cs=cust.groupby(group,observed=True).agg(customers=("customer_id","size"),repeat_customers=("repeat","sum")).reset_index()
        summary=summary.merge(cs,on=group)
        for k in dims:
            if k not in keys:summary[k]="All"
        summary=summary.drop(columns="_all",errors="ignore")
        if len(empty) and not mask[3]:
            ek=[k for k in keys if k in ["city","week_number"]]
            for _,row in empty.iterrows():
                sel=summary.hour_band.isin(["Night","All"])
                for k in ek:sel &= summary[k].eq(row[k])
                summary.loc[sel,"margin"]-=row.store_cost
        cube.append(summary)
    cube=pd.concat(cube,ignore_index=True)
    # Hourly chart and store-level drilldown by filters; repeat KPI comes from cube.
    hourly=post.groupby(dims+["hour","store_id"],as_index=False).agg(orders=("order_id","size"),gmv=("gmv","sum"),
                 net_gmv=("net_gmv","sum"),margin=("contribution_margin","sum"),on_time=("on_time","sum"))
    return cube,hourly

def forecast(orders):
    # Weekly seasonal-naive benchmark, last-two-week holdout; simple mean recent four weeks.
    w=orders[orders.since_launch & orders.hour_band.eq("Night")].groupby("week_number").size().reindex(range(9,17),fill_value=0)
    pred=float(w.iloc[:6].tail(4).mean()); mae=float(np.abs(w.iloc[6:]-pred).mean())
    recent=float(w.tail(4).mean())
    future=pd.DataFrame({"week":range(17,21),"forecast_orders":[round(recent)]*4,
                         "low_scenario":[max(0,round(recent-mae))]*4,"high_scenario":[round(recent+mae)]*4})
    hist=w.rename("night_orders").rename_axis("week").reset_index()
    return hist,future,mae

def run(raw_dir=RAW, save_private=True):
    for p in [PROCESSED,PUBLIC,REPORTS]:p.mkdir(parents=True,exist_ok=True)
    t=load_data(Path(raw_dir))
    d,audit,info=clean_data(t)
    orders,store_nights,band=economics(d,t)
    answers=sql_answers(t,orders,store_nights,band)
    balance,ab,weekly,novelty,behavior=ab_analysis(orders,t)
    cube,hourly=dashboard_data(orders,store_nights)
    hist,future,mae=forecast(orders)
    if save_private:
        d.to_csv(PROCESSED/"cleaned_orders.csv",index=False)
        orders.to_csv(PROCESSED/"orders_with_economics.csv",index=False)
    for df,path in [(audit,REPORTS/"data_quality_audit.csv"),(band,REPORTS/"city_band_economics.csv"),
                    (answers,REPORTS/"zippto_answer_table.csv"),(balance,REPORTS/"randomization_checks.csv"),
                    (ab,REPORTS/"experiment_results.csv"),(weekly,REPORTS/"experiment_weekly.csv"),
                    (behavior,REPORTS/"daytime_behavior.csv"),(future,REPORTS/"forecast.csv"),
                    (hist,REPORTS/"weekly_night_history.csv"),(store_nights,REPORTS/"store_night_audit.csv"),
                    (cube,PUBLIC/"metric_cube.csv"),(hourly,PUBLIC/"hourly_aggregates.csv")]:
        df.to_csv(path,index=False)
    info.update({"delivered_orders":len(d),"post_launch_orders":int(d.since_launch.sum()),"store_nights":len(store_nights),
                 "empty_store_nights":int(store_nights.night_orders.eq(0).sum()),"fixed_cost":float(store_nights.store_cost.sum()),
                 "novelty_change":dict(zip(["difference","ci_low","ci_high","p_value"],map(float,novelty))),
                 "forecast_holdout_mae":mae})
    (REPORTS/"summary.json").write_text(json.dumps(info,indent=2))
    print(json.dumps(info,indent=2)); print(answers[["question","answer"]].to_string(index=False)); print(ab.to_string(index=False))
    return info

if __name__=="__main__":
    run()