from pathlib import Path

import pandas as pd


BASE_DIR = Path(__file__).resolve().parent

files = [
    "golden_dataset.csv",
    "additional_tests.csv"
]

total_questions = 0

for filename in files:

    file_path = BASE_DIR / filename

    df = pd.read_csv(file_path)

    print("\n" + "=" * 60)
    print("DATASET:", filename)
    print("=" * 60)

    print("\nShape:")
    print(df.shape)

    print("\nColumns:")
    print(df.columns.tolist())

    print("\nData types:")
    print(df.dtypes)

    print("\nMissing values:")
    print(df.isnull().sum())

    print("\nDuplicate rows:")
    print(df.duplicated().sum())

    print("\nSample records:")
    print(df.head(3).to_string(index=False))

    total_questions += len(df)


print("\n" + "=" * 60)
print("Total evaluation questions:", total_questions)
print("=" * 60)