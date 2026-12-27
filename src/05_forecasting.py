from analysis import (
    load_data,
    clean_data,
    economics,
    forecast,
    REPORTS
)

if __name__ == "__main__":

    t = load_data()

    d, _, _ = clean_data(t)

    o, _, _ = economics(d, t)

    h, f, mae = forecast(o)

    REPORTS.mkdir(exist_ok=True)

    h.to_csv(
        REPORTS / "weekly_night_history.csv",
        index=False
    )

    f.to_csv(
        REPORTS / "forecast.csv",
        index=False
    )

    print(f.to_string(index=False))

    print("Holdout MAE:", mae)