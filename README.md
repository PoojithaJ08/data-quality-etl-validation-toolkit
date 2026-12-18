# Data Quality & ETL Validation Toolkit

**Poojitha Krishna Jonnalagadda** — Senior SAP Consultant (SD/MM/PP) & Data Engineer · SQL, Python, ETL (9 yrs each)

> **Demonstration note:** This toolkit is a sample built from my data migration work. The data in `sample_data.csv` is synthetic — written to look like a real master-data extract, with a realistic mix of clean and flawed rows. No client data is used anywhere in this project.

---

## Why this exists

Every SAP data load I have worked on — 25,000 master-data records at Infogain, ~4,800 at a CPG manufacturer, 3,500 vendor records at an automotive OEM, ~9,000 customer/material records in retail — succeeded or failed on the quality of the extract, not the load program. A duplicated customer, a missing payment term, or a price with an invalid currency doesn't error politely in a spreadsheet; it errors as a blocked order after go-live.

So before any load, I profile the extract and run a fixed validation rule set. This toolkit is a small, dependency-free version of that step: it reads a CSV extract, applies the rules, and produces the summary report I would attach to a mock-load sign-off — counts checked, passed and failed per rule, with sample failing rows so the data owners can fix defects in the source instead of discovering them in SAP.

## End-to-end scope

This project runs **end to end**: a CSV extract goes in (`sample_data.csv`), the full rule set is applied by `dq_toolkit.py`, and a finished validation report comes out (`sample-output.txt` is the actual output of a real run — counts checked / passed / failed per rule, with sample failing rows). Input → rules → report, nothing in between is mocked. The companion script `jira-splunk-extraction.py` covers the step *before* the extract exists: pulling source data out of Jira and Splunk via their REST APIs into CSVs that a validation flow like this one can consume.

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

- **Data cleansing & validation rules** — missing mandatory fields, duplicate keys, format checks (email, country code, tax ID), and referential gaps (sales org and material group checked against reference sets, price/currency validity)
- **Reconciliation thinking** — every rule reports checked / passed / failed counts, the same shape as the source-vs-loaded reconciliation I run after each mock load (see Project A, `validation-sql-samples.sql`, Check 10)
- **Practical Python** — clean, standard-library-only code that runs anywhere, the way I write validation utilities on project work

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

In a live engagement the reference sets come from the target SAP configuration; here they are constants at the top of the script. When the input data lives in Jira or Splunk rather than in a file, `jira-splunk-extraction.py` is the step that pulls it out via REST API into the CSV shape this toolkit consumes; when the validation runs as part of a larger cloud pipeline, Project C shows that form (Spark/Airflow).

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
