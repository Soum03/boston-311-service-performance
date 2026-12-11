import sys
import pandas as pd

path = sys.argv[1]
df = pd.read_csv(path, encoding="utf-8-sig", low_memory=False)
print("rows, cols:", df.shape)
print("\nnulls %:")
print((df.isna().mean() * 100).round(1).to_string())

for c in ["open_date", "close_date", "target_close_date"]:
    df[c] = pd.to_datetime(df[c], errors="coerce")
print("\nopen_date range:", df.open_date.min(), "->", df.open_date.max())
print("close_date range:", df.close_date.min(), "->", df.close_date.max())
print("target range:", df.target_close_date.min(), "->", df.target_close_date.max())
print("\nopen by month:\n", df.open_date.dt.to_period("M").value_counts().sort_index().to_string())

print("\ndup case_id:", df.case_id.duplicated().sum(), " dup _id:", df._id.duplicated().sum())
for c in ["case_status", "on_time", "closure_reason", "report_source", "assigned_department", "neighborhood"]:
    print(f"\n--- {c} ({df[c].nunique()} unique)")
    print(df[c].value_counts(dropna=False).head(25).to_string())
print("\ncase_topic unique:", df.case_topic.nunique(), " service_name unique:", df.service_name.nunique())
print(df.case_topic.value_counts().head(40).to_string())

print("\ncrosstab status x on_time:")
print(pd.crosstab(df.case_status, df.on_time.fillna("NA")))
print("\nclose before open:", (df.close_date < df.open_date).sum())
print("closed but no close_date:", ((df.case_status == "Closed") & df.close_date.isna()).sum())
print("open but has close_date:", ((df.case_status != "Closed") & df.close_date.notna()).sum())
print("target before open:", (df.target_close_date < df.open_date).sum())
