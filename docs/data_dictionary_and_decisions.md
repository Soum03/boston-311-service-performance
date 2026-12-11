# Boston 311 Dashboard: Data Dictionary and Decisions Log

Source: City of Boston 311 Service Requests, BOS:311 system export (data.boston.gov), downloaded Dec 2026.
Snapshot (extract time): **2026-12-07 13:07:35**. All open/age/overdue values are as of this moment.
Default analysis window: cases opened **2026-07-01 to 2026-11-30**.

## Tables (star schema)

| Table | Rows | Key | Joins to |
|---|---|---|---|
| fact_cases.csv (in fact_cases.zip) | 104,583 (one per case) | case_id | dim_case_type (case_type), dim_department (department), dim_neighborhood (neighborhood), dim_date (open_date_key; close_date_key as an inactive relationship) |
| dim_case_type.csv | 106 | case_type | dim_category (category) |
| dim_category.csv | 9 | category | none (sort_order sets the display order) |
| dim_department.csv | 16 | department | none |
| dim_neighborhood.csv | 27 | neighborhood | none |
| dim_date.csv | 2025-08-01 to 2027-12-31 | date | none |

## fact_cases columns

| Column | Type | Meaning |
|---|---|---|
| case_id | text | Unique case number (e.g. BCS-00244286) |
| open_date / close_date / target_close_date | datetime | Opened, closed (blank if not closed), and the city's target date |
| open_date_key / close_date_key | date | Date only, for joining to dim_date |
| status | text | Open, Closed, or System (Error/Create/Submit records) |
| case_status_raw | text | Original status from the city |
| closure_reason | text | Resolved, Noted, Transitioned, or Not recorded (closed cases only) |
| case_type | text | Original case type (105), or "Unknown" if blank |
| department / team | text | Assigned department and team, or "Unassigned" |
| channel | text | App/Web or Phone |
| neighborhood | text | Neighborhood, filled from coordinates where possible; otherwise "Unknown / Outside Boston" |
| neighborhood_imputed | true/false | True if the neighborhood was filled in from nearby cases |
| city_council_district, zip_code, latitude, longitude | mixed | Location fields as published |
| coords_valid | true/false | Coordinates fall inside a box around Boston |
| target_days | number | Days the city allows (target - open) |
| resolution_days | number | Days to close (closed cases only) |
| age_days | number | Days open at the snapshot (open cases only) |
| age_bucket | text | 0-2, 3-7, 8-14, 15-30, 30+ days (open cases only) |
| is_overdue | 1/0 | Closed after target, or open past target at the snapshot. Blank when in_kpi is false. |
| closed_on_time | 1/0 | Closed on or before target (closed cases only) |
| in_kpi | true/false | False for 90 rows: 80 with no target date and 10 more with system statuses |
| in_window | true/false | Opened Jul 1 to Nov 30, 2026 |
| city_on_time_flag | text | The city's own ONTIME/OVERDUE flag. Use for validation only. |

## Decisions log

| # | Decision | Reason | Effect |
|---|---|---|---|
| 1 | Categories are based on the **problem reported**, not the location or the department | Department is its own dimension; mixing them makes categories inconsistent | 8 types moved (see data/processed/complaint_type_list.csv) |
| 2 | 9 categories: Trash & Sanitation; Streets, Sidewalks & Public Space; Animals & Public Health; Parking, Vehicles & Bikes; Trees, Parks & Green Space; Street Lights & Signals; Housing & Buildings; General / Other; Unknown / Not Categorized | Few enough to compare, specific enough to act on | 3 categories renamed to cover their contents |
| 3 | Rare types (<30 cases) kept as their own types | The category level already groups them; merging would lose detail | No change to counts |
| 4 | 63 cases with no type go to "Unknown / Not Categorized" | Keeps "General / Other" accurate | These cases also have no target date, so they are outside the on-time KPIs |
| 5 | Closed cases with no closure reason are labelled "Not recorded" | Shows the gap instead of hiding it | 2,154 cases (1,967 in the window) |
| 6 | Missing neighborhoods filled from the 5 nearest cases, only if all 5 are within 250 m and at least 4 agree | Hold-out test: the rule applies to 98.2% of cases and is right 98.88% of the time | 448 filled; 94 stay "Unknown / Outside Boston" |
| 7 | Overdue is calculated from the dates, not from the city's on_time flag | The city flag is stale for 1,142 open cases | Overdue open cases: 11,193 (city flag says 10,055) |
| 8 | 90 rows excluded from on-time/overdue KPIs but kept in volume counts | A target date is needed to calculate the KPI | 104,493 rows in KPIs |
| 9 | Default window Jul 1 to Nov 30, 2026 | Data before July is incomplete (system switch); December is partial | 81,270 KPI cases |
| 10 | "Resolved" and "Resolved successfully" merged | Same outcome | 52,709 Resolved in the window |
| 11 | closure_comments, photo columns, and street addresses dropped | Not used; free text may contain personal details; photos are always empty | Smaller, safer dataset |
