# Data Quality & ETL Validation Toolkit

**Poojitha Krishna Jonnalagadda** — Senior SAP Consultant (SD/MM/PP) & Data Engineer · SQL, Python, ETL (9 yrs each)

> **Demonstration note:** This toolkit is a sample built from my data migration work. The data in `sample_data.csv` is synthetic — written to look like a real master-data extract, with a realistic mix of clean and flawed rows. No client data is used anywhere in this project.

---

## Why I built this

Every SAP data load I've worked on — 25,000 master-data records at Infogain, ~4,800 at a CPG manufacturer, 3,500 vendor records at an automotive OEM, ~9,000 customer/material records in retail — succeeded or failed on the quality of the extract, not the load program. A duplicated customer, a missing payment term, a price with an invalid currency: none of that errors politely in a spreadsheet. It errors as a blocked order after go-live.

So before any load, I profile the extract and run a fixed set of validation rules over it. This toolkit is a small version of that step, with no dependencies. It reads a CSV extract, applies the rules, and produces the summary report I'd attach to a mock-load sign-off — how many rows were checked, passed and failed per rule, with sample failing rows, so the data owners can fix defects at source instead of finding them in SAP.

It runs end to end, by the way. CSV in (`sample_data.csv`), rules applied by `dq_toolkit.py`, finished report out — `sample-output.txt` is the actual output of a real run, not a mock-up. The companion script, `jira-splunk-extraction.py`, covers the step before the extract exists: getting source data out of Jira and Splunk over their REST APIs and into CSVs a flow like this can consume.

## Architecture

```mermaid
flowchart TD
    A[Source CSV Extract] --> C[Validation Rules Engine - dq_toolkit]
    B[Jira and Splunk REST Extraction] --> C
    C --> D[Clean Rows]
    C --> E[Defect Report - Counts and Sample Failing Rows]
    D --> F[Pre-load Sign-off]
    E --> F
```

The rules engine checks: missing mandatory fields, duplicate keys, format checks for email and country and tax ID, reference checks for sales org and material group, and price and currency validity.

## What it demonstrates

- The rule set itself — missing mandatory fields, duplicate keys, format checks (email, country code, tax ID), and referential gaps, where a sales org or material group doesn't exist in the reference set, or a price/currency combination isn't valid
- Reconciliation thinking. Every rule reports checked / passed / failed, which is the same shape as the source-vs-loaded reconciliation I run after each mock load (Project A, `validation-sql-samples.sql`, Check 10)
- Plain Python, standard library only, that runs anywhere. That's deliberate — it's how I write validation utilities on project work, where I can't always install things

## Files

| File | Contents |
|---|---|
| `dq_toolkit.py` | The validation script (Python 3, standard library only — `csv`, `re`, `sys`) |
| `sample_data.csv` | 40 synthetic customer/material records — a realistic mix of clean and flawed rows |
| `sample-output.txt` | The actual output of running the script on the sample data |
| `jira-splunk-extraction.py` | REST API extraction sample — Jira issue search (JQL, paginated, API-token auth) and Splunk search jobs (Bearer token), flattened to CSV. Placeholder config via environment variables; no real endpoints or credentials |

## How to run

```bash
python3 dq_toolkit.py                # validates sample_data.csv
python3 dq_toolkit.py my_extract.csv # validates any CSV with the same columns
```

Expected columns: `record_id, record_type, name, sales_org, country_code, email, tax_id, material_group, unit_price, currency`

## The rules

1. **Missing mandatory fields** — record_id, record_type, name, sales_org, country_code must be populated
2. **Duplicate record keys** — record_id must be unique across the extract
3. **Email format** — customer records must carry a valid contact email
4. **Country code format** — exactly 2 uppercase letters (ISO style)
5. **Sales org reference check** — sales_org must exist in the reference set (a referential gap here means the record can never be ordered against)
6. **Material group reference check** — material records must carry a valid material group
7. **Price & currency validity** — material unit_price must be a positive number in a recognised currency
8. **Tax ID format** — where present, 8–15 alphanumeric characters

In a live engagement the reference sets come from the target SAP configuration; here they're constants at the top of the script. And when the validation runs as part of a bigger cloud pipeline rather than as a pre-load step, Project C shows that form (Spark/Airflow).

## Skills demonstrated — mapped to my Data Engineer resume

| Resume skill | Where it is demonstrated here |
|---|---|
| Python (9 yrs) | `dq_toolkit.py` and `jira-splunk-extraction.py` — standard-library-only, runnable as-is |
| Data validation / data quality | The 8-rule validation set, with per-rule pass/fail counts and sample failing rows |
| Data cleansing | Duplicate detection, format normalisation checks, referential-gap checks against reference sets |
| ETL / data pipelines | Extract (file or REST API) → validate → report flow, end to end |
| Data migration & cutover support | The toolkit mirrors the pre-load profiling and mock-load sign-off reporting I run on SAP programmes (25,000 records at Infogain; ~4,800 at a CPG manufacturer; 3,500 vendor records at an automotive OEM) |
| Reconciliation | Checked / passed / failed accounting per rule — the same shape as source-vs-loaded reconciliation (Project A, Check 10) |
| Jira & Splunk via REST APIs (API-token auth) | `jira-splunk-extraction.py` — JQL search with pagination; Splunk search-job lifecycle (create → poll → results) |
| SQL | The SQL form of these checks is in Project A (`validation-sql-samples.sql`); the cloud/Snowflake/dbt forms are in Project C |
| Master data management | The rule set is written for customer/material master data — duplicates, mandatory fields, sales-org and material-group references |

---

*Prepared by Poojitha Krishna Jonnalagadda · pkj08.work@gmail.com · 757-804-7949 · linkedin.com/in/poojithaj11*
