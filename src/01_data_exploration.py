from analysis import load_data
if __name__=="__main__":
    t=load_data()
    for name,table in t.items():
        if hasattr(table,"shape"): print(name,table.shape)
    o=t["orders"]
    print(o.head());print(o.dtypes);print(o.isna().sum())
    print(o.status.value_counts());print(o.city.value_counts());print(o.source_system.value_counts())
    print("Exact duplicates:",o.duplicated().sum(),"Duplicate IDs:",o.duplicated("order_id").sum())
    print(t["cost"])