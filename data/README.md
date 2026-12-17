# Data

## Source

City of Boston, **311 Service Requests** (BOS:311 system export), published on Analyze Boston: https://data.boston.gov/dataset/311-service-requests

The file used here was downloaded on **Dec 7, 2026** (latest timestamp in the file: 2026-12-07 13:07:35). It has 104,583 rows and 29 columns. The city updates this dataset regularly, so a new download will have more rows and slightly different numbers.

## raw/ (not in the repo)

The raw export is not committed because it includes street addresses, free-text staff comments and photo links. To rerun the pipeline, download the CSV from the link above and save it as:

```
data/raw/311_Service_Requests.csv
```

## processed/

Output of `src/04_build_dataset.py`. These are the files the Power BI report loads.

| File | What it is |
|---|---|
| `fact_cases.zip` | `fact_cases.csv`: one row per case (104,583 rows). Zipped to stay under GitHub's upload limit, so unzip it before loading. Addresses and comments are removed. |
| `dim_case_type.csv` | 106 case types and their category |
| `dim_category.csv` | 9 categories with a display order |
| `dim_department.csv` | 16 departments with short names |
| `dim_neighborhood.csv` | 27 neighborhoods |
| `dim_date.csv` | Calendar from 2025-08-01 to 2027-12-31 |
| `Boston311_data.xlsx` | All six tables in one Excel workbook, with three helper columns. This is the file the Power BI report loads (made by `src/06_make_powerbi_workbook.py`). |
| `complaint_type_list.csv` | The reviewed complaint-type list: every case type, its category, volume, main department and review notes |
| `reference_kpis.xlsx` | The expected numbers, used to check that Power BI matches Python |
| `build_log.json` | Row counts and checks from the last build |

Column definitions are in `docs/data_dictionary_and_decisions.md`.
