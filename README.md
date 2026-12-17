# Boston 311: Service Request Performance

How quickly does the City of Boston resolve the problems residents report through 311, and where is the backlog building up?

This project takes the city's raw 311 export (104,583 service requests), cleans and models it in Python, and turns it into a Power BI dashboard that tracks on-time performance, resolution speed and the overdue backlog by category, department and neighborhood.

![Overview page of the Power BI dashboard](images/dashboard_1_overview.png)

## Dashboard

Five pages, built in Power BI ([.pbix file](powerbi/Boston311.pbix) · [PDF export](powerbi/Boston311_dashboard.pdf)):

| Page | What it answers |
|---|---|
| [Overview](images/dashboard_1_overview.png) | How many cases, how fast they close, and which categories miss their targets |
| [Backlog & Aging](images/dashboard_2_backlog.png) | How old the open backlog is and which case types are most overdue |
| [Resolution](images/dashboard_3_resolution.png) | On-time rate, speed and backlog by category and by department |
| [Location](images/dashboard_4_location.png) | Where the overdue cases are, and how neighborhoods compare |
| [About the Data](images/dashboard_5_about.png) | The overdue rule checked against the city's own flag, plus definitions |

The first four pages have filters for category, department, neighborhood, channel and month. With no filters set, every number matches the Python pipeline exactly.

## Key findings (cases opened Jul 1 – Nov 30, 2026)

- **Most cases close fast.** Of 81,270 cases, 85.7% of the closed ones met the city's target. The median case closed in 0.29 days (about 7 hours), and 90% closed within 3 days.
- **The open backlog is mostly late.** 10,290 cases were still open on Dec 7, and 9,355 of them (90.9%) were already past their target date. 8,023 had been open for more than 30 days.
- **Physical repairs are the problem, not trash or parking.** Trash & Sanitation (33,609 cases) closed 90.8% on time. Streets, Sidewalks & Public Space closed only 63.7% on time and holds 4,539 overdue open cases.
- **One case type stands out.** Sidewalk Repair has 2,144 overdue open cases, and the typical one is 89 days past its target.
- **The city's own on-time flag is out of date.** For 1,142 open cases the city still says "on time" after the target date has passed. Recalculating from the dates gives 11,193 overdue open cases in the full file, compared with 10,055 by the city's flag.

## What I did

1. **Explored the data** ([notebook](notebooks/boston311_eda.ipynb)): missing values, data quality checks, volume over time, resolution time, service targets and backlog.
2. **Built a standard complaint-type list.** I grouped the 105 case types into 9 categories by the problem reported (not by department), and reviewed every ambiguous, rare or split-ownership type by hand.
3. **Validated an overdue rule** against the city's flag: 99.98% match on closed cases. The mismatches on open cases turned out to be the city's flag not updating.
4. **Filled in missing neighborhoods** from the 5 nearest cases with coordinates, only when all 5 were within 250 m and at least 4 agreed. On a hold-out test of 3,000 cases with known neighborhoods, the rule could be applied to 98.2% of them and was right 98.88% of the time. 448 cases were filled; 94 stay "Unknown".
5. **Modeled the data as a star schema** (one fact table, five dimensions) with DAX measures, and wrote a reference file of expected numbers so the Power BI report can be checked against Python.
6. **Built the Power BI report**: a custom dark theme and page backgrounds, five pages and color rules: teal for on time, amber for a warning, coral for overdue.

Every decision is logged with its reason and effect in [docs/data_dictionary_and_decisions.md](docs/data_dictionary_and_decisions.md).

## Repository

```
├── notebooks/boston311_eda.ipynb      exploratory analysis, with findings
├── src/
│   ├── 01_profile_raw.py              quick profile of the raw export
│   ├── 02_validate_on_time_flag.py    overdue rule vs the city's flag
│   ├── 03_draft_type_list.py          draft category for each case type, with review flags
│   ├── category_map.py                draft case type → category mapping
│   ├── 04_build_dataset.py            final cleaning, neighborhood fill, star schema, reference KPIs
│   ├── 05_make_powerbi_design_kit.py  theme, page backgrounds and layout positions
│   └── 06_make_powerbi_workbook.py    one Excel workbook for Power BI
├── data/
│   ├── README.md                      source and how to get the raw file
│   └── processed/                     tables loaded by Power BI
├── docs/
│   ├── data_dictionary_and_decisions.md
│   └── dax_measures.md
├── powerbi/                           Boston311.pbix, PDF export, theme, page backgrounds
└── images/                            dashboard screenshots
```

## Run it yourself

```bash
pip install -r requirements.txt
# download the raw CSV to data/raw/311_Service_Requests.csv (see data/README.md)
python src/03_draft_type_list.py data/raw/311_Service_Requests.csv data/processed/draft_type_list.csv
python src/04_build_dataset.py data/raw/311_Service_Requests.csv data/processed/draft_type_list.csv data/processed
python src/06_make_powerbi_workbook.py data/processed data/processed/Boston311_data.xlsx
```

This writes `fact_cases.csv`, the five dimension tables, the final complaint-type list and `reference_kpis.xlsx`. With the Dec 7, 2026 file, the output is identical to the files in `data/processed/` (`fact_cases.csv` is stored there zipped). A newer download will give different numbers.

## Tools

Python (pandas, NumPy, scikit-learn, matplotlib, seaborn), Jupyter, Power BI, DAX

## Data

City of Boston 311 Service Requests, [Analyze Boston](https://data.boston.gov/dataset/311-service-requests). Street addresses and free-text comments were dropped from the processed data.
