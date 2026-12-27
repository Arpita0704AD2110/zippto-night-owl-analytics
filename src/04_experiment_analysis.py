from analysis import (
    load_data,
    clean_data,
    economics,
    ab_analysis,
    REPORTS
)

if __name__ == "__main__":

    t = load_data()

    d, _, _ = clean_data(t)

    o, _, _ = economics(d, t)

    b, a, w, n, behavior = ab_analysis(o, t)

    REPORTS.mkdir(exist_ok=True)

    for df, file in [
        (b, "randomization_checks"),
        (a, "experiment_results"),
        (w, "experiment_weekly"),
        (behavior, "daytime_behavior")
    ]:

        df.to_csv(
            REPORTS / (file + ".csv"),
            index=False
        )

    print(b.to_string(index=False))

    print(a.to_string(index=False))

    print("Novelty contrast:", n)