from analysis import load_data,clean_data,PROCESSED,REPORTS
if __name__=="__main__":
    d,audit,info=clean_data(load_data())
    PROCESSED.mkdir(parents=True,exist_ok=True);REPORTS.mkdir(exist_ok=True)
    d.to_csv(PROCESSED/"cleaned_orders.csv",index=False)
    audit.to_csv(REPORTS/"data_quality_audit.csv",index=False)
    print(info);print("Delivered:",len(d));print(audit.to_string(index=False))