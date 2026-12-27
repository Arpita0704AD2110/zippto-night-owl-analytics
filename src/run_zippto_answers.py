from analysis import (
    load_data,
    clean_data,
    economics,
    sql_answers,
    REPORTS
)

if __name__ == "__main__":

    t = load_data()

    d, _, _ = clean_data(t)

    o, s, b = economics(d, t)

    answers = sql_answers(t, o, s, b)

    REPORTS.mkdir(exist_ok=True)

    answers.to_csv(
        REPORTS / "zippto_answer_table.csv",
        index=False
    )

    print(
        answers[
            ["question", "answer"]
        ].to_string(index=False)
    )