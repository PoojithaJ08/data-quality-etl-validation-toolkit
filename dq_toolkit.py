#!/usr/bin/env python3
"""
Data Quality & ETL Validation Toolkit
Poojitha Krishna Jonnalagadda - Senior SAP Consultant / Data Engineer

Demonstration sample built from my data migration experience: before any
master-data load, I profile the extract and run a fixed set of validation
rules - missing mandatory fields, duplicate keys, format checks and
referential gaps - so defects are fixed in the source extract instead of
surfacing as blocked orders and failed loads in SAP.

Usage:
    python3 dq_toolkit.py [input_csv]

Reads a CSV of customer/material master-data-like records and prints a
summary report: rows checked, and per rule the passed/failed counts with
sample failing rows. Standard library only (csv, re, sys).

Exit code is 0 when the file was processed (data failures are reported,
not raised); 1 on a usage/IO error.
"""

import csv
import re
import sys

# --------------------------------------------------------------------------
# Reference data (in a real engagement these come from the SAP configuration:
# sales organisations, material groups and currencies valid for the load).
# --------------------------------------------------------------------------
VALID_SALES_ORGS = {"1000", "2000", "3000", "4000"}
VALID_MATERIAL_GROUPS = {"RAW", "PACK", "FG", "SPARE"}
VALID_CURRENCIES = {"USD", "EUR", "GBP", "INR"}

MANDATORY_FIELDS = ["record_id", "record_type", "name", "sales_org", "country_code"]

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
COUNTRY_RE = re.compile(r"^[A-Z]{2}$")
TAX_ID_RE = re.compile(r"^[A-Za-z0-9]{8,15}$")

MAX_SAMPLES_PER_RULE = 5


def clean(value):
    """Normalise a raw CSV cell: None -> '', strip whitespace."""
    return (value or "").strip()


# --------------------------------------------------------------------------
# Validation rules. Each returns a list of (row_number, record_id, reason)
# for the rows it checked and failed. `checked` counts are tracked by the
# runner, based on which rows the rule applies to.
# --------------------------------------------------------------------------

def rule_missing_mandatory(rows):
    failures = []
    for row in rows:
        missing = [f for f in MANDATORY_FIELDS if not clean(row.get(f))]
        if missing:
            failures.append((row["_rownum"], clean(row.get("record_id")) or "(no id)",
                             "missing mandatory field(s): " + ", ".join(missing)))
    return failures


def rule_duplicate_key(rows):
    seen = {}
    failures = []
    for row in rows:
        key = clean(row.get("record_id"))
        if not key:
            continue  # blank keys are reported by the mandatory-fields rule
        if key in seen:
            failures.append((row["_rownum"], key,
                             f"duplicate record_id, first seen on row {seen[key]}"))
        else:
            seen[key] = row["_rownum"]
    return failures


def rule_email_format(rows):
    """Customer records only: a valid contact email is required."""
    failures = []
    for row in rows:
        if clean(row.get("record_type")).lower() != "customer":
            continue
        email = clean(row.get("email"))
        if not email:
            failures.append((row["_rownum"], clean(row.get("record_id")),
                             "customer email is missing"))
        elif not EMAIL_RE.match(email):
            failures.append((row["_rownum"], clean(row.get("record_id")),
                             f"invalid email format: {email!r}"))
    return failures


def rule_country_code_format(rows):
    failures = []
    for row in rows:
        code = clean(row.get("country_code"))
        if code and not COUNTRY_RE.match(code):
            failures.append((row["_rownum"], clean(row.get("record_id")),
                             f"country_code {code!r} is not 2 uppercase letters"))
    return failures


def rule_sales_org_reference(rows):
    """Referential gap: sales_org must exist in the reference set."""
    failures = []
    for row in rows:
        org = clean(row.get("sales_org"))
        if org and org not in VALID_SALES_ORGS:
            failures.append((row["_rownum"], clean(row.get("record_id")),
                             f"sales_org {org!r} not in reference set {sorted(VALID_SALES_ORGS)}"))
    return failures


def rule_material_group_reference(rows):
    """Material records only: material_group is required and must be valid."""
    failures = []
    for row in rows:
        if clean(row.get("record_type")).lower() != "material":
            continue
        group = clean(row.get("material_group"))
        if not group:
            failures.append((row["_rownum"], clean(row.get("record_id")),
                             "material_group is missing"))
        elif group not in VALID_MATERIAL_GROUPS:
            failures.append((row["_rownum"], clean(row.get("record_id")),
                             f"material_group {group!r} not in reference set {sorted(VALID_MATERIAL_GROUPS)}"))
    return failures


def rule_price_validity(rows):
    """Material records only: unit_price must be a positive number and the
    currency must be a recognised code."""
    failures = []
    for row in rows:
        if clean(row.get("record_type")).lower() != "material":
            continue
        raw_price = clean(row.get("unit_price"))
        currency = clean(row.get("currency"))
        try:
            price = float(raw_price)
            if price <= 0:
                failures.append((row["_rownum"], clean(row.get("record_id")),
                                 f"unit_price {raw_price!r} is not positive"))
                continue
        except ValueError:
            failures.append((row["_rownum"], clean(row.get("record_id")),
                             f"unit_price {raw_price!r} is not a number"))
            continue
        if currency not in VALID_CURRENCIES:
            failures.append((row["_rownum"], clean(row.get("record_id")),
                             f"currency {currency!r} not in reference set {sorted(VALID_CURRENCIES)}"))
    return failures


def rule_tax_id_format(rows):
    failures = []
    for row in rows:
        tax_id = clean(row.get("tax_id"))
        if tax_id and not TAX_ID_RE.match(tax_id):
            failures.append((row["_rownum"], clean(row.get("record_id")),
                             f"tax_id {tax_id!r} is not 8-15 alphanumeric characters"))
    return failures


# (name, applies_to_description, function, row_filter_for_checked_count)
RULES = [
    ("Missing mandatory fields", "all rows", rule_missing_mandatory,
     lambda r: True),
    ("Duplicate record keys", "all rows", rule_duplicate_key,
     lambda r: True),
    ("Email format (customers)", "customer rows", rule_email_format,
     lambda r: clean(r.get("record_type")).lower() == "customer"),
    ("Country code format", "rows with a country_code", rule_country_code_format,
     lambda r: bool(clean(r.get("country_code")))),
    ("Sales org reference check", "rows with a sales_org", rule_sales_org_reference,
     lambda r: bool(clean(r.get("sales_org")))),
    ("Material group reference check", "material rows", rule_material_group_reference,
     lambda r: clean(r.get("record_type")).lower() == "material"),
    ("Price & currency validity", "material rows", rule_price_validity,
     lambda r: clean(r.get("record_type")).lower() == "material"),
    ("Tax ID format", "rows with a tax_id", rule_tax_id_format,
     lambda r: bool(clean(r.get("tax_id")))),
]


def main(argv):
    input_path = argv[1] if len(argv) > 1 else "sample_data.csv"

    try:
        with open(input_path, newline="", encoding="utf-8") as fh:
            reader = csv.DictReader(fh)
            rows = []
            for i, row in enumerate(reader, start=2):  # line 1 is the header
                row["_rownum"] = i
                rows.append(row)
    except OSError as exc:
        print(f"ERROR: cannot read {input_path}: {exc}", file=sys.stderr)
        return 1

    print("=" * 68)
    print("DATA QUALITY VALIDATION REPORT")
    print("=" * 68)
    print(f"Input file : {input_path}")
    print(f"Rows read  : {len(rows)}")
    print()

    total_failed_rows = set()
    print(f"{'Rule':38} {'Checked':>8} {'Passed':>7} {'Failed':>7}")
    print("-" * 68)
    results = []
    for name, scope, func, applies in RULES:
        checked = sum(1 for r in rows if applies(r))
        failures = func(rows)
        failed = len(failures)
        results.append((name, scope, failures))
        for rownum, _rid, _reason in failures:
            total_failed_rows.add(rownum)
        print(f"{name:38} {checked:>8} {checked - failed:>7} {failed:>7}")
    print("-" * 68)
    print(f"Rows with at least one failure: {len(total_failed_rows)} of {len(rows)}")
    print(f"Clean rows                     : {len(rows) - len(total_failed_rows)} of {len(rows)}")
    print()
    print("SAMPLE FAILING ROWS (up to %d per rule)" % MAX_SAMPLES_PER_RULE)
    print("-" * 68)
    for name, _scope, failures in results:
        if not failures:
            continue
        print(f"\n[{name}]")
        for rownum, record_id, reason in failures[:MAX_SAMPLES_PER_RULE]:
            print(f"  row {rownum:>3}  {record_id or '(no id)':12}  {reason}")
    print()
    print("End of report.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
