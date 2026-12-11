# DAX measures

All measures live in a `_Measures` table. Every measure leaves out the 90 rows with no target date or a system status (`in_kpi = FALSE`).

## Calculated column (fact_cases)

```dax
Days Past Target =
VAR Snapshot = DATE(2026, 12, 7) + TIME(13, 7, 35)
RETURN
    IF (
        fact_cases[status] = "Open" && fact_cases[is_overdue] = 1,
        ROUND ( ( Snapshot - fact_cases[target_close_date] ) * 1.0, 1 )
    )
```

The snapshot is fixed at the moment the data was extracted. `NOW()` would make the numbers drift every day.

## Counts

```dax
Cases = CALCULATE ( COUNTROWS ( fact_cases ), fact_cases[in_kpi] = TRUE () )

Closed Cases = CALCULATE ( [Cases], fact_cases[status] = "Closed" )

Open Cases = CALCULATE ( [Cases], fact_cases[status] = "Open" )

Closed On Time = CALCULATE ( [Closed Cases], fact_cases[closed_on_time] = 1 )

Open Past Target = CALCULATE ( [Open Cases], fact_cases[is_overdue] = 1 )
```

## Rates (percentage, 1 decimal)

```dax
% Closed On Time = DIVIDE ( [Closed On Time], [Closed Cases] )

% Open Past Target = DIVIDE ( [Open Past Target], [Open Cases] )
```

## Days to close (2 decimals)

`PERCENTILE.INC` calculates percentiles the same way as pandas, so the results match the Python pipeline.

```dax
Median Days to Close =
CALCULATE (
    MEDIAN ( fact_cases[resolution_days] ),
    fact_cases[in_kpi] = TRUE (),
    fact_cases[status] = "Closed"
)

P90 Days to Close =
CALCULATE (
    PERCENTILE.INC ( fact_cases[resolution_days], 0.9 ),
    fact_cases[in_kpi] = TRUE (),
    fact_cases[status] = "Closed"
)

Median Days Past Target =
CALCULATE (
    MEDIAN ( fact_cases[Days Past Target] ),
    fact_cases[in_kpi] = TRUE ()
)
```

## Validation (About page)

```dax
City Flag Match % =
VAR Rows = FILTER ( fact_cases, fact_cases[in_kpi] = TRUE () )
VAR Matches =
    COUNTROWS (
        FILTER (
            Rows,
            ( fact_cases[is_overdue] = 1 && fact_cases[city_on_time_flag] = "OVERDUE" )
                || ( fact_cases[is_overdue] = 0 && fact_cases[city_on_time_flag] = "ONTIME" )
        )
    )
RETURN DIVIDE ( Matches, COUNTROWS ( Rows ) )
```

## Headline sentence (Card visual, follows the filters)

```dax
Headline =
FORMAT ( [% Closed On Time], "0.0%" ) & " of closed cases met the city's target, but "
    & FORMAT ( [Open Past Target], "#,0" ) & " cases are still open past their target date."
```

## Expected values (no slicers, Jul–Nov 2026 window)

| Check | Expected |
|---|---|
| fact_cases rows | 104,583 |
| Cases | 81,270 |
| Closed Cases / Open Cases | 70,980 / 10,290 |
| % Closed On Time | 85.7% |
| Median / P90 Days to Close | 0.29 / 2.97 |
| Open Past Target | 9,355 (90.9% of open) |
| Trees, Parks & Green Space on time | 68.0% |
| Public Works: cases / on time | 50,066 / 87.9% |
| Oct 2026: cases / on time | 17,509 / 86.2% |
| Open cases aged 30+ days | 8,023 |
| Sidewalk Repair open past target | 2,144 (median 89.0 days past) |
| Dorchester + Oct 2026 | 2,381 cases, 85.1% on time, median 0.30 days, 409 open past target |

All of these come from `data/processed/reference_kpis.xlsx`, which the Python build script writes.
