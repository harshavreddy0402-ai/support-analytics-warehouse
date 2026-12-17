# Support Analytics Data Warehouse

## SLA recovery

Open [SLA recovery](http://127.0.0.1:8773/?page=analysis) after starting the portal below.
Additional consecutive on-time resolutions needed to reach a hypothetical 95% target with no new breaches. The chart summarizes the snapshot; filters narrow the table and CSV export.
Run `python3 -m unittest test_decisions test_key_audit` for regression checks.

## Investigate record quality

Run `python3 portal.py` and open [Key audit](http://127.0.0.1:8773/?page=audit).
The portal uses the generated report if present, otherwise the checked-in sample. The source filename appears in the header. The audit checks **year + month + team_name** in the records snapshot, not the entire upstream history.
Open **Replay lab** to compare a retry, a conflicting update and an incomplete key without changing source data.
Run `python3 -m unittest test_key_audit` to verify the rules.

```mermaid
flowchart LR
    A[records snapshot] --> B{Complete key?}
    B -->|No| C[Missing key]
    B -->|Yes| D{Seen before?}
    D -->|No| E[Keep reference]
    D -->|Yes| F[Compare fields]
    F --> G[Replay or conflict]
```

A standalone, AI-assisted portfolio project demonstrating SQL dimensional modeling and KPI reporting for a fictional customer support operation. All customers, teams, tickets and results are synthetic.

## Business problem

Support leaders need consistent visibility of ticket volume, resolution duration, still-open tickets and SLA performance without repeating complex joins. A star schema separates descriptive dimensions from measurable ticket facts.

```mermaid
erDiagram
    DIM_CUSTOMER ||--o{ FACT_TICKET : customer
    DIM_TEAM ||--o{ FACT_TICKET : team
    DIM_PRIORITY ||--o{ FACT_TICKET : priority
    DIM_DATE ||--o{ FACT_TICKET : opened_date
    DIM_DATE ||--o{ FACT_TICKET : resolved_date
    DIM_CUSTOMER {
        int customer_key PK
        string customer_id
        string segment
    }
    DIM_TEAM {
        int team_key PK
        string team_name
    }
    DIM_PRIORITY {
        int priority_key PK
        int sla_hours
    }
    DIM_DATE {
        int date_key PK
        string calendar_date
    }
    FACT_TICKET {
        string ticket_id PK
        int resolution_seconds
        int customer_key FK
        int team_key FK
        int priority_key FK
        int opened_date_key FK
        int resolved_date_key FK
    }
```

## Skills demonstrated

- Dimensional modeling: star schema, fact grain, surrogate keys, role-playing date dimension
- Python ETL: CSV contracts, timezone-aware timestamps, dimension lookups and atomic refresh
- SQL: integrity constraints, joins, conditional aggregation, views and indexing
- Analytics: ticket lifecycle, average resolution time and SLA calculations
- Data-quality tests: referential integrity, reproducibility, rollback and business metric correctness

## Run it

Python 3.10+ with built-in SQLite; no external dependencies.

```bash
python warehouse.py
python -m unittest -v
```

The script generates a SQLite database and a monthly team report. See [sample report](sample_monthly_metrics.csv) for the generated fixture output.

## Verified demonstration KPIs

| Team | Opened | Resolved | Still open | Avg resolution hours | SLA met (resolved) |
|---|---:|---:|---:|---:|---:|
| Client Services | 4 | 3 | 1 | 21.0 | 66.67% |
| Platform Support | 4 | 3 | 1 | 8.0 | 66.67% |

Eight source ticket records become eight fact rows. Priority targets are illustrative: Critical 2 hours, High 8 hours, Medium 24 hours, Low 72 hours.

## Model and reporting definitions

Fact grain: one row per ticket, as observed in the input snapshot. Date keys represent UTC calendar dates. The same date dimension plays two roles: opened and resolved. Customer and team dimensions are current-state attributes (Type 1), not historical Type 2 dimensions.

`monthly_team_metrics` groups by **opening month** and team; resolution counts and duration are measured for that opening cohort, not by the month of resolution. Unresolved tickets are excluded from average resolution and resolved SLA rates. A resolved ticket is SLA-compliant when its elapsed resolution time is at or below its priority target.

`segment_priority_metrics` groups by customer segment and priority. Both are SQL views defined in `reporting.sql`.

## Production boundaries

This is a reproducible local warehouse snapshot, not a production deployment. It does not track every ticket status transition, business-hours calendars, reopened tickets or open-ticket aging. Production extensions could include an event fact, effective-dated dimensions, incremental ingestion, business calendars, scheduled jobs, a cloud warehouse and BI semantic layers. The schema and query logic are portable concepts, but SQLite syntax should be adapted when migrating to a different database.

Study and run the project before presenting it; use its actual synthetic demonstration results, not claims about employer performance.
