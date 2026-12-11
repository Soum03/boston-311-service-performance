"""Final build: apply the reviewed complaint-type list and data decisions, write Power BI tables + reference KPIs.
usage: python src/04_build_dataset.py <raw.csv> <draft_type_list.csv> <outdir>
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.neighbors import BallTree

raw, draft_path, out = sys.argv[1], sys.argv[2], Path(sys.argv[3])
out.mkdir(parents=True, exist_ok=True)
log = {}

# ------------------------------------------------------------------ 1. complaint-type list
CAT_RENAME = {
    "Streets, Sidewalks & Signs": "Streets, Sidewalks & Public Space",
    "Parking & Vehicles": "Parking, Vehicles & Bikes",
    "Trees & Parks": "Trees, Parks & Green Space",
}
MOVES = {  # case_type: (final_category, reason)
    "Park Litter & Debris": ("Trash & Sanitation", "Categorized by the problem (trash), not the location (park)."),
    "Park Overflowing Trash Can": ("Trash & Sanitation", "Categorized by the problem (trash), not the location (park)."),
    "Park Dead Animal": ("Animals & Public Health", "Categorized by the problem (dead animal), matching Dead Animal General."),
    "Park Light Outage": ("Street Lights & Signals", "Categorized by the problem (lighting), matching Street Light Outage."),
    "Park Graffiti": ("Streets, Sidewalks & Public Space", "Grouped with Illegal Graffiti: same problem, different location."),
    "Overgrown Weeds": ("Trees, Parks & Green Space", "Vegetation problem; grouped with pruning and planting."),
    "Bicycle Racks / Bicycle Parking": ("Parking, Vehicles & Bikes", "Bike parking sits with vehicle parking and Abandoned Bicycles."),
    "Bluebikes": ("Parking, Vehicles & Bikes", "Bike-share issue; grouped with other bike and parking items."),
}
KEEP_REASONS = {
    "Dead Animal General": "Kept in Animals & Public Health: the problem is an animal even though Public Works collects it. Department is shown separately.",
    "Illegal Graffiti": "Kept in Streets, Sidewalks & Public Space (renamed to cover graffiti, vending and signage) instead of adding a category for ~1,700 cases.",
    "Utility Contractor Complaints": "Kept in Streets, Sidewalks & Public Space: complaints are about street and sidewalk openings.",
    "Unauthorized Vending": "Kept in Streets, Sidewalks & Public Space: vending blocks sidewalks and public space.",
    "Needle Pickup": "Kept in Animals & Public Health: a public health hazard handled by the Public Health Commission.",
    "Rat Activity": "Kept in Animals & Public Health: a pest/public health problem, even though Inspectional Services handles it.",
    "Illegally Blocked Sidewalk": "Kept in Streets, Sidewalks & Public Space: the problem is sidewalk access, not parking enforcement.",
    "Overflowing or Un-kept Dumpster": "Kept in Trash & Sanitation: the problem is trash, even though Inspectional Services handles it.",
}
tl = pd.read_csv(draft_path)
tl["final_category"] = tl.draft_category.replace(CAT_RENAME)
tl["decision_note"] = ""
for t, (cat, why) in MOVES.items():
    tl.loc[tl.case_type == t, ["final_category", "decision_note"]] = [cat, "MOVED: " + why]
for t, why in KEEP_REASONS.items():
    tl.loc[tl.case_type == t, "decision_note"] = "KEPT: " + why
rare = tl.cases < 30
tl.loc[rare & tl.decision_note.eq(""), "decision_note"] = "RARE: kept as its own type; the category level groups it with similar types."
tl.loc[tl.case_type == "Other", "decision_note"] = "CATCH-ALL: kept in General / Other; flagged as a limitation."
unknown_row = pd.DataFrame([{"case_type": "Unknown", "draft_category": "", "final_category": "Unknown / Not Categorized",
                             "decision_note": "Cases logged with no case type (63). Also have no target date."}])
tl = pd.concat([tl, unknown_row], ignore_index=True)
tl.to_csv(out / "complaint_type_list_FINAL.csv", index=False)
log["categories"] = tl.groupby("final_category").case_type.count().to_dict()
log["types_moved"] = len(MOVES)

# ------------------------------------------------------------------ 2. load + clean
df = pd.read_csv(raw, encoding="utf-8-sig", low_memory=False)
for c in ["open_date", "close_date", "target_close_date"]:
    df[c] = pd.to_datetime(df[c], errors="coerce")
SNAP = max(df.open_date.max(), df.close_date.max())
log["rows_raw"] = len(df)
log["snapshot"] = str(SNAP)

df["case_type"] = df.case_topic.fillna("Unknown")
cat_map = dict(zip(tl.case_type, tl.final_category))
df["category"] = df.case_type.map(cat_map)
assert df.category.notna().all()

df["status"] = df.case_status.map({"Closed": "Closed", "In progress": "Open", "Needs Reallocation": "Open",
                                   "Error": "System", "Create": "System", "Submit": "System"})
reason = df.closure_reason.replace({"Resolved successfully": "Resolved"})
df["closure_reason"] = np.where(df.status.eq("Closed"), reason.fillna("Not recorded"), None)
df["department"] = df.assigned_department.fillna("Unassigned")
df["team"] = df.assigned_team.fillna("Unassigned")
df["channel"] = df.report_source.map({"BOS311": "App/Web", "Call": "Phone"}).fillna(df.report_source)

# ------------------------------------------------------------------ 3. coordinates + neighborhood fill
in_box = df.latitude.between(42.22, 42.40) & df.longitude.between(-71.20, -70.98)
df["coords_valid"] = in_box
log["coords_missing"] = int(df.latitude.isna().sum())
log["coords_outside_boston_box"] = int((df.latitude.notna() & ~in_box).sum())

known = df[df.neighborhood.notna() & in_box]
X = np.radians(known[["latitude", "longitude"]].to_numpy())
tree = BallTree(X, metric="haversine")
K, MAX_M, MIN_AGREE = 5, 250, 4
R = 6_371_000

def knn_vote(points):
    dist, idx = tree.query(np.radians(points), k=K)
    labels = known.neighborhood.to_numpy()[idx]
    out_lab, ok = [], []
    for row_l, row_d in zip(labels, dist * R):
        vals, cnt = np.unique(row_l, return_counts=True)
        best = vals[cnt.argmax()]
        good = (row_d.max() <= MAX_M) and (cnt.max() >= MIN_AGREE)
        out_lab.append(best); ok.append(good)
    return np.array(out_lab), np.array(ok)

# hold-out test on known cases (exclude each point itself by using k+1 trick on a sample)
rng = np.random.default_rng(42)
sample = known.sample(3000, random_state=42)
dist, idx = tree.query(np.radians(sample[["latitude", "longitude"]].to_numpy()), k=K + 1)
labels = known.neighborhood.to_numpy()[idx[:, 1:]]
d = dist[:, 1:] * R
pred, ok = [], []
for row_l, row_d in zip(labels, d):
    vals, cnt = np.unique(row_l, return_counts=True)
    pred.append(vals[cnt.argmax()]); ok.append(row_d.max() <= MAX_M and cnt.max() >= MIN_AGREE)
pred, ok = np.array(pred), np.array(ok)
truth = sample.neighborhood.to_numpy()
log["knn_holdout"] = {"tested": 3000, "rule_applies_pct": round(ok.mean() * 100, 1),
                      "accuracy_when_rule_applies_pct": round((pred[ok] == truth[ok]).mean() * 100, 2)}

df["neighborhood_imputed"] = False
miss = df.neighborhood.isna() & in_box
lab, good = knn_vote(df.loc[miss, ["latitude", "longitude"]].to_numpy())
fill_idx = df.loc[miss].index[good]
df.loc[fill_idx, "neighborhood"] = lab[good]
df.loc[fill_idx, "neighborhood_imputed"] = True
df["neighborhood"] = df.neighborhood.fillna("Unknown / Outside Boston")
log["neighborhood_missing_raw"] = int(miss.sum() + (df.neighborhood_imputed.eq(False) & df.neighborhood.eq("Unknown / Outside Boston") & ~in_box).sum())
log["neighborhood_filled"] = int(len(fill_idx))
log["neighborhood_still_unknown"] = int(df.neighborhood.eq("Unknown / Outside Boston").sum())

# ------------------------------------------------------------------ 4. KPI fields (as of snapshot)
df["target_days"] = (df.target_close_date - df.open_date).dt.total_seconds() / 86400
df["resolution_days"] = ((df.close_date - df.open_date).dt.total_seconds() / 86400).where(df.status.eq("Closed"))
df["age_days"] = ((SNAP - df.open_date).dt.total_seconds() / 86400).where(df.status.eq("Open"))
df["age_bucket"] = pd.cut(df.age_days, [-1, 2, 7, 14, 30, 1e9],
                          labels=["0-2 days", "3-7 days", "8-14 days", "15-30 days", "30+ days"]).astype(object)
df["in_kpi"] = df.status.isin(["Open", "Closed"]) & df.target_close_date.notna()
end = df.close_date.where(df.status.eq("Closed"), SNAP)
df["is_overdue"] = np.where(df.in_kpi, (end > df.target_close_date).astype(int), np.nan)
df["closed_on_time"] = np.where(df.in_kpi & df.status.eq("Closed"), (df.close_date <= df.target_close_date).astype(int), np.nan)
df["in_window"] = df.open_date.ge("2026-07-01") & df.open_date.lt("2026-12-01")
df["open_date_key"] = df.open_date.dt.normalize()
df["close_date_key"] = df.close_date.dt.normalize()
df["city_on_time_flag"] = df.on_time

fact_cols = ["case_id", "open_date", "open_date_key", "close_date", "close_date_key", "target_close_date",
             "status", "case_status", "closure_reason", "case_type", "department", "team", "channel",
             "neighborhood", "neighborhood_imputed", "city_council_district", "zip_code", "latitude", "longitude",
             "coords_valid", "target_days", "resolution_days", "age_days", "age_bucket", "is_overdue",
             "closed_on_time", "in_kpi", "in_window", "city_on_time_flag"]
fact = df[fact_cols].rename(columns={"case_status": "case_status_raw"})
for c in ["target_days", "resolution_days", "age_days"]:
    fact[c] = fact[c].round(3)
fact.to_csv(out / "fact_cases.csv", index=False)

# ------------------------------------------------------------------ 5. dimension tables
dim_type = tl[["case_type", "final_category"]].rename(columns={"final_category": "category"})
type_stats = df.groupby("case_type").agg(main_department=("department", lambda s: s.mode().iat[0]),
                                         median_target_days=("target_days", "median")).round(1)
dim_type = dim_type.merge(type_stats, on="case_type", how="left")
assert set(fact.case_type) <= set(dim_type.case_type)
dim_type.to_csv(out / "dim_case_type.csv", index=False)

cat_order = ["Trash & Sanitation", "Streets, Sidewalks & Public Space", "Animals & Public Health",
             "Parking, Vehicles & Bikes", "Trees, Parks & Green Space", "Street Lights & Signals",
             "Housing & Buildings", "General / Other", "Unknown / Not Categorized"]
pd.DataFrame({"category": cat_order, "sort_order": range(1, len(cat_order) + 1)}).to_csv(out / "dim_category.csv", index=False)

dept_short = {"Public Works Department (PWD)": "Public Works", "Boston Transportation Department (BTD)": "Transportation",
              "Parks & Recreation": "Parks & Recreation", "Animal Care & Control": "Animal Care & Control",
              "Boston Public Health Commission (BPHC)": "Public Health Commission", "Boston 311": "Boston 311",
              "Inspectional Services": "Inspectional Services", "City of Boston Property Management": "Property Management",
              "Neighborhood Services": "Neighborhood Services", "Unassigned": "Unassigned"}
dim_dept = pd.DataFrame({"department": sorted(fact.department.unique())})
dim_dept["department_short"] = dim_dept.department.map(dept_short).fillna(dim_dept.department)
dim_dept.to_csv(out / "dim_department.csv", index=False)

dim_n = fact.groupby("neighborhood").agg(cases=("case_id", "size")).reset_index()
dim_n.to_csv(out / "dim_neighborhood.csv", index=False)

dates = pd.date_range("2025-08-01", "2027-12-31", freq="D")
dim_date = pd.DataFrame({"date": dates})
dim_date["year"] = dim_date.date.dt.year
dim_date["month_num"] = dim_date.date.dt.month
dim_date["month"] = dim_date.date.dt.strftime("%b %Y")
dim_date["month_start"] = dim_date.date.dt.to_period("M").dt.start_time
dim_date["weekday"] = dim_date.date.dt.day_name()
dim_date["weekday_num"] = dim_date.date.dt.dayofweek + 1
dim_date["is_weekend"] = dim_date.weekday_num >= 6
dim_date["in_window"] = dim_date.date.between("2026-07-01", "2026-11-30")
dim_date.to_csv(out / "dim_date.csv", index=False)

# ------------------------------------------------------------------ 6. reference KPIs (window + in_kpi)
w = fact[fact.in_window & fact.in_kpi]
wc, wo = w[w.status.eq("Closed")], w[w.status.eq("Open")]

def kpis(g):
    c, o = g[g.status.eq("Closed")], g[g.status.eq("Open")]
    return pd.Series({
        "cases": len(g), "closed": len(c), "open": len(o), "open_overdue": int(o.is_overdue.sum()),
        "pct_closed_on_time": round(c.closed_on_time.mean() * 100, 1) if len(c) else np.nan,
        "median_days_to_close": round(c.resolution_days.median(), 2) if len(c) else np.nan,
        "p90_days_to_close": round(c.resolution_days.quantile(.9), 2) if len(c) else np.nan,
    })

overall = kpis(w).to_frame("value")
overall.loc["mean_days_to_close"] = round(wc.resolution_days.mean(), 2)
overall.loc["pct_open_overdue"] = round(wo.is_overdue.mean() * 100, 1)
overall.loc["median_days_past_target_open_overdue"] = round(((SNAP - wo[wo.is_overdue == 1].target_close_date).dt.total_seconds() / 86400).median(), 1)
w2 = w.merge(dim_type[["case_type", "category"]], on="case_type", how="left")
by_cat = w2.groupby("category").apply(kpis, include_groups=False).reindex([c for c in cat_order if c in set(w2.category)])
by_dept = w.groupby("department").apply(kpis, include_groups=False).sort_values("cases", ascending=False)
by_n = w.groupby("neighborhood").apply(kpis, include_groups=False).sort_values("cases", ascending=False)
by_m = w.assign(month=w.open_date.dt.strftime("%Y-%m")).groupby("month").apply(kpis, include_groups=False)
by_ch = w.groupby("channel").apply(kpis, include_groups=False)
aging = wo.age_bucket.value_counts().reindex(["0-2 days", "3-7 days", "8-14 days", "15-30 days", "30+ days"]).fillna(0).astype(int).to_frame("open_cases")
top_backlog = wo[wo.is_overdue == 1].case_type.value_counts().head(15).to_frame("open_overdue")
closure_mix = wc.closure_reason.value_counts().to_frame("closed_cases")
fo = fact[fact.in_kpi]
validation = pd.DataFrame({
    "group": ["Closed", "Open", "All"],
    "cases": [int(fo.status.eq("Closed").sum()), int(fo.status.eq("Open").sum()), len(fo)],
})
calc = np.where(fo.is_overdue == 1, "OVERDUE", "ONTIME")
match = calc == fo.city_on_time_flag.to_numpy()
validation["match_pct"] = [round(match[fo.status.eq("Closed").to_numpy()].mean() * 100, 2),
                           round(match[fo.status.eq("Open").to_numpy()].mean() * 100, 2), round(match.mean() * 100, 2)]
validation["mismatches"] = [int((~match[fo.status.eq("Closed").to_numpy()]).sum()), int((~match[fo.status.eq("Open").to_numpy()]).sum()), int((~match).sum())]

with pd.ExcelWriter(out / "reference_kpis.xlsx") as xw:
    overall.to_excel(xw, sheet_name="Overall")
    by_cat.to_excel(xw, sheet_name="By category")
    by_dept.to_excel(xw, sheet_name="By department")
    by_n.to_excel(xw, sheet_name="By neighborhood")
    by_m.to_excel(xw, sheet_name="By month")
    by_ch.to_excel(xw, sheet_name="By channel")
    aging.to_excel(xw, sheet_name="Aging")
    top_backlog.to_excel(xw, sheet_name="Top backlog types")
    closure_mix.to_excel(xw, sheet_name="Closure reasons")
    validation.to_excel(xw, sheet_name="Validation", index=False)

log["fact_rows"] = len(fact)
log["window_kpi_cases"] = len(w)
json.dump(log, open(out / "build_log.json", "w"), indent=2, default=str)
print(json.dumps(log, indent=2, default=str))
print("\nOVERALL\n", overall.to_string())
print("\nBY CATEGORY\n", by_cat.to_string())
print("\nVALIDATION\n", validation.to_string())
print("\nCLOSURE\n", closure_mix.to_string())
print("\nNEIGHBORHOOD top\n", by_n.head(8).to_string())
