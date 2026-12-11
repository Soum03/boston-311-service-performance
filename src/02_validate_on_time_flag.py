import sys
import pandas as pd

df = pd.read_csv(sys.argv[1], encoding="utf-8-sig", low_memory=False)
for c in ["open_date", "close_date", "target_close_date"]:
    df[c] = pd.to_datetime(df[c], errors="coerce")

snap_candidates = {
    "max_open": df.open_date.max(),
    "max_close": df.close_date.max(),
    "max_any": max(df.open_date.max(), df.close_date.max()),
}
closed = df.case_status.eq("Closed")
for name, snap in snap_candidates.items():
    end = df.close_date.where(closed, snap)
    calc = (end > df.target_close_date).map({True: "OVERDUE", False: "ONTIME"})
    calc[df.target_close_date.isna()] = "NO_TARGET"
    m = (calc == df.on_time)
    print(name, snap, "match %:", round(m.mean() * 100, 3), " closed:", round(m[closed].mean() * 100, 3), " open:", round(m[~closed].mean() * 100, 3))

snap = snap_candidates["max_any"]
end = df.close_date.where(closed, snap)
df["calc"] = (end > df.target_close_date).map({True: "OVERDUE", False: "ONTIME"})
mis = df[(df.calc != df.on_time)]
print("\nmismatches:", len(mis))
print(pd.crosstab(mis.case_status, [mis.on_time, mis.calc]))
mis = mis.assign(gap_h=((mis.close_date.where(mis.case_status.eq("Closed"), snap)) - mis.target_close_date).dt.total_seconds() / 3600)
print(mis.gap_h.describe())
print(mis[["case_id", "case_status", "open_date", "close_date", "target_close_date", "on_time", "calc", "gap_h"]].head(15).to_string())
# open cases: overdue flag vs target in past
op = df[~closed]
print("\nopen cases target<snap vs flag:")
print(pd.crosstab(op.target_close_date < snap, op.on_time))
