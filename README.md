# Data Quality & ETL Validation Toolkit

**Poojitha Krishna Jonnalagadda** — Senior SAP Consultant (SD/MM/PP) & Data Engineer · SQL, Python, ETL (9 yrs each)

> **Demonstration note:** This toolkit is a sample built from my data migration work. The data in `sample_data.csv` is synthetic — written to look like a real master-data extract, with a realistic mix of clean and flawed rows. No client data is used anywhere in this project.

---

## Why this exists

Every SAP data load I have worked on — 25,000 master-data records at Infogain, ~4,800 at a CPG manufacturer, 3,500 vendor records at an automotive OEM, ~9,000 customer/material records in retail — succeeded or failed on the quality of the extract, not the load program. A duplicated customer, a missing payment term, or a price with an invalid currency doesn't error politely in a spreadsheet; it errors as a blocked order after go-live.

So before any load, I profile the extract and run a fixed validation rule set. This toolkit is a small, dependency-free version of that step: it reads a CSV extract, applies the rules, and produces the summary report I would attach to a mock-load sign-off — counts checked, passed and failed per rule, with sample failing rows so the data owners can fix defects in the source instead of discovering them in SAP.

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

In a live engagement the reference sets come from the target SAP configuration; here they are constants at the top of the script, which is also where I would wire in Jira/Splunk REST API extracts or a pipeline step (Airflow/ETL) when the validation runs as part of a larger data pipeline.

---

*Prepared by Poojitha Krishna Jonnalagadda · pkj08.work@gmail.com · 757-804-7949 · linkedin.com/in/poojithaj11*
