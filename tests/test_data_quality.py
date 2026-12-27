import json
from pathlib import Path
import pandas as pd
import numpy as np

ROOT=Path(__file__).resolve().parents[1]
R=ROOT/"reports"
def test_cleaning_reconciliation():
    s=json.loads((R/"summary.json").read_text())
    assert s["raw_rows"]-s["duplicate_ids"]-s["unique_tests"]-s["refund_rows"]-s["cancelled"]==s["delivered_orders"]==316981
    assert s["raw_utc_rows"]==102224
    assert s["store_nights"]==896 and s["fixed_cost"]==2060800

def test_sql_and_dashboard_agree():
    answers=pd.read_csv(R/"zippto_answer_table.csv").set_index("question")
    margin=pd.DataFrame(json.loads(answers.loc[6,"answer"])).set_index("hour_band")
    cube=pd.read_csv(ROOT/"data/dashboard/metric_cube.csv",dtype={"week_number":str})
    a=cube[(cube.city=="All")&(cube.week_number=="All")&(cube.experiment_group=="All")]
    for band in ("Day","Night"):
        row=a[a.hour_band.eq(band)].iloc[0]
        assert row.orders==margin.loc[band,"orders"]
        assert np.isclose(round(row.margin/row.orders,2),margin.loc[band,"margin_per_order_inr"])
    night=a[a.hour_band.eq("Night")].iloc[0]
    q8=json.loads(answers.loc[8,"answer"])[0]
    assert night.customers==q8["night_customers"]
    assert night.repeat_customers==q8["repeat_customers"]

def test_experiment_denominator():
    exp=json.loads(pd.read_csv(R/"zippto_answer_table.csv").set_index("question").loc[12,"answer"])
    assert sum(i["assigned_users"] for i in exp)==42000
    assert sum(i["night_orders"] for i in exp)==29343