from analysis import (
    load_data,
    clean_data,
    economics,
    REPORTS
)

if __name__ == "__main__":

    t = load_data()

    d, _, _ = clean_data(t)

    _, s, b = economics(d, t)

    REPORTS.mkdir(exist_ok=True)

    b.to_csv(
        REPORTS / "city_band_economics.csv",
        index=False
    )

    s.to_csv(
        REPORTS / "store_night_audit.csv",
        index=False
    )

    print(b.to_string(index=False))