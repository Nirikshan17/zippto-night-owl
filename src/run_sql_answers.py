import duckdb
from pathlib import Path

con = duckdb.connect()

sql_text = Path("sql/answers.sql").read_text(encoding="utf-8")

queries = [
    q.strip()
    for q in sql_text.split(";")
    if q.strip()
]

question_number = 0

for query in queries:

    result = con.execute(query)

    # Only print statements that return actual result columns
    if result.description is not None:
        columns = [column[0] for column in result.description]

        # Skip the setup statement if it returns no meaningful data
        if columns == ["Count"]:
            continue

        question_number += 1

        print("\n" + "=" * 60)
        print(f"QUESTION {question_number}")
        print("=" * 60)

        print(result.fetchdf().to_string(index=False))

con.close()