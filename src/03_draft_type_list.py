"""Draft standard complaint-type list for review. usage: python src/03_draft_type_list.py <raw.csv> <out.csv>"""
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).parent))
from category_map import TOPIC_TO_CATEGORY  # noqa: E402

df = pd.read_csv(sys.argv[1], encoding="utf-8-sig", low_memory=False)
for c in ["open_date", "close_date", "target_close_date"]:
    df[c] = pd.to_datetime(df[c], errors="coerce")
df["target_days"] = (df.target_close_date - df.open_date).dt.total_seconds() / 86400
closed = df[df.case_status.eq("Closed")]
on_time = closed.groupby("case_topic").on_time.apply(lambda s: round((s == "ONTIME").mean() * 100, 1))

g = df.groupby("case_topic").agg(
    cases=("case_id", "size"),
    main_department=("assigned_department", lambda s: s.mode().iat[0] if s.notna().any() else "Unassigned"),
    departments=("assigned_department", "nunique"),
    main_dept_share=("assigned_department", lambda s: round(s.value_counts(normalize=True).iat[0] * 100, 1) if s.notna().any() else 0),
    median_target_days=("target_days", "median"),
    max_target_days=("target_days", "max"),
).join(on_time.rename("pct_closed_on_time"))
g = g.sort_values("cases", ascending=False)
g["pct_of_all_cases"] = (g.cases / g.cases.sum() * 100).round(2)
g["cumulative_pct"] = g.pct_of_all_cases.cumsum().round(1)
g["draft_category"] = g.index.map(TOPIC_TO_CATEGORY)
g[["median_target_days", "max_target_days"]] = g[["median_target_days", "max_target_days"]].round(1)

AMBIGUOUS = {
    "Dead Animal General": "Handled by Public Works, not Animal Care. Animals & Public Health or Trash & Sanitation?",
    "Park Litter & Debris": "Trees & Parks (where it is) or Trash & Sanitation (what it is)?",
    "Park Overflowing Trash Can": "Trees & Parks or Trash & Sanitation?",
    "Park Dead Animal": "Trees & Parks or Animals & Public Health?",
    "Park Light Outage": "Trees & Parks or Street Lights & Signals?",
    "Park Graffiti": "Trees & Parks, or group with Illegal Graffiti?",
    "Illegal Graffiti": "Streets, Sidewalks & Signs, or its own Graffiti & Vandalism category?",
    "Overgrown Weeds": "Streets, Sidewalks & Signs or Trees & Parks?",
    "Utility Contractor Complaints": "Streets, Sidewalks & Signs, or a separate Utilities/Construction group?",
    "Unauthorized Vending": "Streets, Sidewalks & Signs or General / Other?",
    "Needle Pickup": "Animals & Public Health, or its own Public Health category?",
    "Rat Activity": "Animals & Public Health or Housing & Buildings (handled by Inspectional Services)?",
    "Illegally Blocked Sidewalk": "Streets, Sidewalks & Signs or Parking & Vehicles?",
    "Bicycle Racks / Bicycle Parking": "Streets, Sidewalks & Signs or Parking & Vehicles?",
    "Bluebikes": "Streets, Sidewalks & Signs or Parking & Vehicles?",
    "Overflowing or Un-kept Dumpster": "Trash & Sanitation, but handled by Inspectional Services.",
}

def flag(row):
    notes = []
    t = row.name
    if t in AMBIGUOUS:
        notes.append("AMBIGUOUS: " + AMBIGUOUS[t])
    if t == "Other":
        notes.append("CATCH-ALL: check closure comments for what these really are.")
    if row.cases < 30:
        notes.append("RARE (<30 cases): keep, or merge into a broader type?")
    if row.main_dept_share < 90:
        notes.append(f"SPLIT OWNERSHIP: only {row.main_dept_share:.0f}% go to {row.main_department}.")
    if pd.notna(row.max_target_days) and row.max_target_days > 30:
        notes.append(f"LONG TARGET: some targets up to {row.max_target_days:.0f} days; check outliers.")
    return " | ".join(notes)

g["review_flag"] = g.apply(flag, axis=1)
g["final_category"] = ""  # for Soumya to fill in
g.index.name = "case_type"
cols = ["draft_category", "final_category", "cases", "pct_of_all_cases", "cumulative_pct", "main_department",
        "main_dept_share", "median_target_days", "max_target_days", "pct_closed_on_time", "review_flag"]
g[cols].to_csv(sys.argv[2])
print(g[cols].head(12).to_string())
print("\ntypes:", len(g), " flagged:", (g.review_flag != "").sum(), " ambiguous:", g.review_flag.str.contains("AMBIG").sum(),
      " rare:", g.review_flag.str.contains("RARE").sum())
print("top 10 types cover", g.cumulative_pct.iloc[9], "% ; top 20 cover", g.cumulative_pct.iloc[19], "%")
print("missing case type rows:", df.case_topic.isna().sum())
