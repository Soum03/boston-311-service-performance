"""Build the one-file Excel workbook that the Power BI report loads (six tables, one per sheet).

Adds three helper columns so no Power Query work is needed in the browser:
  age_sort          1-5, sorts the age buckets in order
  days_past_target  days an open case is past its target, at the fixed snapshot (Dec 7, 2026, 1:07:35 p.m.)
  map_cell          ~250 m grid cell for the backlog map

usage: python src/06_make_powerbi_workbook.py <processed_dir> <output.xlsx>
       (processed_dir must hold fact_cases.csv and the dim_*.csv files from 04_build_dataset.py)
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import xlsxwriter

SRC, OUT = Path(sys.argv[1]), sys.argv[2]
SNAPSHOT = pd.Timestamp("2026-12-07 13:07:35")

f = pd.read_csv(SRC / "fact_cases.csv", low_memory=False, parse_dates=["open_date_key", "target_close_date"])
f["age_sort"] = f.age_bucket.map({"0-2 days": 1, "3-7 days": 2, "8-14 days": 3, "15-30 days": 4, "30+ days": 5})
overdue_open = (f.status == "Open") & (f.is_overdue == 1)
f["days_past_target"] = np.where(overdue_open, ((SNAPSHOT - f.target_close_date).dt.total_seconds() / 86400).round(1), np.nan)
cell = (f.latitude * 400).round().astype("Int64").astype(str) + "_" + (f.longitude * 300).round().astype("Int64").astype(str)
f["map_cell"] = np.where(f.coords_valid, cell, None)
keep = ["case_id", "open_date_key", "target_close_date", "status", "case_type", "department", "channel", "neighborhood",
        "latitude", "longitude", "coords_valid", "resolution_days", "age_bucket", "age_sort", "is_overdue", "closed_on_time",
        "days_past_target", "map_cell", "in_kpi", "in_window", "city_on_time_flag"]
f = f[keep].rename(columns={"open_date_key": "open_date"})

tables = {
    "fact_cases": f,
    "dim_case_type": pd.read_csv(SRC / "dim_case_type.csv")[["case_type", "category"]],
    "dim_category": pd.read_csv(SRC / "dim_category.csv"),
    "dim_department": pd.read_csv(SRC / "dim_department.csv"),
    "dim_neighborhood": pd.read_csv(SRC / "dim_neighborhood.csv")[["neighborhood"]],
    "dim_date": pd.read_csv(SRC / "dim_date.csv", parse_dates=["date", "month_start"])[["date", "month", "month_start", "in_window"]],
}


def cell_value(v):
    if v is None or v is pd.NaT or v is pd.NA or (isinstance(v, float) and np.isnan(v)):
        return None
    if isinstance(v, pd.Timestamp):
        return v.to_pydatetime()
    if isinstance(v, (bool, np.bool_)):
        return bool(v)
    if isinstance(v, np.integer):
        return int(v)
    if isinstance(v, np.floating):
        return float(v)
    return v


wb = xlsxwriter.Workbook(OUT)
date_fmt = wb.add_format({"num_format": "yyyy-mm-dd"})
datetime_fmt = wb.add_format({"num_format": "yyyy-mm-dd hh:mm:ss"})
for name, df in tables.items():
    ws = wb.add_worksheet(name)
    cols = []
    for c in df.columns:
        fmt = datetime_fmt if c == "target_close_date" else date_fmt if c in ("open_date", "date", "month_start") else None
        cols.append({"header": c, "format": fmt} if fmt else {"header": c})
    data = [[cell_value(v) for v in row] for row in df.itertuples(index=False)]
    ws.add_table(0, 0, len(df), len(df.columns) - 1, {"name": name, "columns": cols, "data": data, "style": "Table Style Light 9"})
    print(f"{name}: {len(df):,} rows")
wb.close()
