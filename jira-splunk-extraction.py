#!/usr/bin/env python3
"""
Jira & Splunk REST API Extraction — Reporting Extract Sample
Poojitha Krishna Jonnalagadda - Senior SAP Consultant / Data Engineer

Demonstration sample built from my project experience: I have used Jira and
Splunk via their REST APIs (API-token authentication) to extract data for
reporting - for example, pulling test-cycle defect data out of Jira and
interface/load error events out of Splunk, so they can be analysed and
reported alongside the migration validation results instead of being read
off screens one ticket or one search at a time.

What this script does:
  1. Jira  - searches issues with JQL (paginated) and flattens the fields a
             defect/test report needs into rows.
  2. Splunk - runs a search via the REST jobs endpoint, polls until the job
             completes, and downloads the results.
  3. Writes both extracts to CSV files that feed the same validation /
             reporting flow as dq_toolkit.py.

Configuration is via environment variables - NO real endpoints, tokens or
credentials are stored in this file:

    JIRA_BASE_URL    e.g. https://your-domain.atlassian.net
    JIRA_USER_EMAIL  the account email for the API token
    JIRA_API_TOKEN   API token (Jira Cloud: id.atlassian.com API tokens)
    SPLUNK_BASE_URL  e.g. https://splunk.example.com:8089
    SPLUNK_TOKEN     Splunk authentication token (Bearer)

Usage:
    python3 jira-splunk-extraction.py jira    [--jql "..."] [--out jira.csv]
    python3 jira-splunk-extraction.py splunk  [--search "..."] [--out splunk.csv]

With no configuration set, the script prints what it would call and exits -
so it is safe to run anywhere as a demonstration. Standard library only
(urllib), so there is nothing to install.
"""

import argparse
import base64
import csv
import json
import os
import sys
import time
import urllib.parse
import urllib.request

# ---------------------------------------------------------------------------
# HTTP helper - one place that knows about auth headers and JSON.
# ---------------------------------------------------------------------------

def http_json(method, url, headers, data=None, timeout=60):
    body = None
    hdrs = dict(headers)
    if data is not None:
        body = urllib.parse.urlencode(data).encode("utf-8")
        hdrs["Content-Type"] = "application/x-www-form-urlencoded"
    req = urllib.request.Request(url, data=body, headers=hdrs, method=method)
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


# ---------------------------------------------------------------------------
# JIRA - issue search with JQL, paginated.
# Jira Cloud auth: HTTP Basic with account email + API token.
# ---------------------------------------------------------------------------

JIRA_FIELDS = ["key", "summary", "status", "priority", "assignee",
               "created", "updated", "issuetype"]


def jira_headers():
    email = os.environ["JIRA_USER_EMAIL"]
    token = os.environ["JIRA_API_TOKEN"]
    basic = base64.b64encode(f"{email}:{token}".encode()).decode()
    return {"Authorization": f"Basic {basic}", "Accept": "application/json"}


def fetch_jira_issues(jql, page_size=100):
    """Return a flat list of issue dicts for the given JQL search."""
    base = os.environ["JIRA_BASE_URL"].rstrip("/")
    headers = jira_headers()
    rows, start_at = [], 0
    while True:
        params = urllib.parse.urlencode({
            "jql": jql,
            "startAt": start_at,
            "maxResults": page_size,
            "fields": ",".join(JIRA_FIELDS),
        })
        page = http_json("GET", f"{base}/rest/api/3/search?{params}", headers)
        for issue in page.get("issues", []):
            f = issue.get("fields", {})
            assignee = (f.get("assignee") or {}).get("displayName", "")
            rows.append({
                "key": issue.get("key", ""),
                "summary": f.get("summary", ""),
                "type": (f.get("issuetype") or {}).get("name", ""),
                "status": (f.get("status") or {}).get("name", ""),
                "priority": (f.get("priority") or {}).get("name", ""),
                "assignee": assignee,
                "created": f.get("created", ""),
                "updated": f.get("updated", ""),
            })
        start_at += len(page.get("issues", []))
        if start_at >= page.get("total", 0) or not page.get("issues"):
            return rows


# ---------------------------------------------------------------------------
# SPLUNK - create a search job, poll for completion, download results.
# Auth: Bearer token. (Splunk Enterprise / Cloud REST, port 8089 style API.)
# ---------------------------------------------------------------------------

def splunk_headers():
    return {"Authorization": f"Bearer {os.environ['SPLUNK_TOKEN']}",
            "Accept": "application/json"}


def fetch_splunk_events(search, earliest="-24h", poll_seconds=2, max_polls=60):
    """Run a Splunk search and return the result rows as dicts."""
    base = os.environ["SPLUNK_BASE_URL"].rstrip("/")
    headers = splunk_headers()
    if not search.strip().lower().startswith("search"):
        search = "search " + search
    job = http_json("POST", f"{base}/services/search/jobs", headers,
                    data={"search": search, "earliest_time": earliest,
                          "output_mode": "json"})
    sid = job["sid"]
    for _ in range(max_polls):
        state = http_json("GET", f"{base}/services/search/jobs/{sid}",
                          headers | {"Accept": "application/json"},
                          )
        entry = (state.get("entry") or [{}])[0]
        if (entry.get("content") or {}).get("dispatchState") == "DONE":
            break
        time.sleep(poll_seconds)
    else:
        raise TimeoutError(f"Splunk job {sid} did not finish in time")
    results = http_json(
        "GET",
        f"{base}/services/search/jobs/{sid}/results?output_mode=json&count=0",
        headers)
    return results.get("results", [])


# ---------------------------------------------------------------------------
# Output + CLI
# ---------------------------------------------------------------------------

def write_csv(rows, path):
    if not rows:
        print(f"no rows returned - {path} not written")
        return
    with open(path, "w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)
    print(f"wrote {len(rows)} rows to {path}")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[2])
    sub = parser.add_subparsers(dest="command", required=True)

    p_jira = sub.add_parser("jira", help="extract Jira issues via JQL")
    p_jira.add_argument("--jql", default="project = MIG AND type = Defect "
                                         "ORDER BY created DESC")
    p_jira.add_argument("--out", default="jira_extract.csv")

    p_spl = sub.add_parser("splunk", help="extract Splunk search results")
    p_spl.add_argument("--search",
                       default="index=sap_interfaces status=51 | "
                               "stats count by interface, error_text")
    p_spl.add_argument("--out", default="splunk_extract.csv")

    args = parser.parse_args(argv)

    if args.command == "jira":
        if not all(k in os.environ for k in
                   ("JIRA_BASE_URL", "JIRA_USER_EMAIL", "JIRA_API_TOKEN")):
            print("Jira not configured - set JIRA_BASE_URL, JIRA_USER_EMAIL "
                  "and JIRA_API_TOKEN.\nWould call: GET "
                  "{JIRA_BASE_URL}/rest/api/3/search?jql=... "
                  "(Basic auth: account email + API token)")
            return 0
        write_csv(fetch_jira_issues(args.jql), args.out)
    else:
        if not all(k in os.environ for k in ("SPLUNK_BASE_URL", "SPLUNK_TOKEN")):
            print("Splunk not configured - set SPLUNK_BASE_URL and "
                  "SPLUNK_TOKEN.\nWould call: POST "
                  "{SPLUNK_BASE_URL}/services/search/jobs, poll the job, "
                  "then GET .../results (Bearer token auth)")
            return 0
        write_csv(fetch_splunk_events(args.search), args.out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
