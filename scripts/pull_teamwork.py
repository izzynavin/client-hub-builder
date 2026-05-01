#!/usr/bin/env python3
"""Pull Teamwork data for a client and dump raw JSON to the cache.

Usage:
  python3 pull_teamwork.py [<slug>]
  # omit <slug> to pull all configured clients

Reads per-client config from clients/{slug}/config.json. Writes raw JSON
to .cache/{slug}.json.

Requires TEAMWORK_API_KEY env var (basic auth on api.teamwork.com).
"""

import json
import os
import sys
import time
import urllib.parse
import urllib.request
from base64 import b64encode
from datetime import date
from concurrent.futures import ThreadPoolExecutor, as_completed

from _lib import list_client_slugs, load_config, cache_path

API_KEY = os.environ.get("TEAMWORK_API_KEY")
SUBDOMAIN = os.environ.get("TEAMWORK_SUBDOMAIN")
if not API_KEY:
    sys.exit("ERROR: TEAMWORK_API_KEY not set")
if not SUBDOMAIN:
    sys.exit("ERROR: TEAMWORK_SUBDOMAIN not set (the prefix in https://<this>.teamwork.com)")

BASE = f"https://{SUBDOMAIN}.teamwork.com"
AUTH = "Basic " + b64encode(f"{API_KEY}:x".encode()).decode()
HEADERS = {"Authorization": AUTH, "Accept": "application/json"}


def fetch(path, params=None):
    qs = ("?" + urllib.parse.urlencode(params)) if params else ""
    url = f"{BASE}{path}{qs}"
    req = urllib.request.Request(url, headers=HEADERS)
    for attempt in range(3):
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                return json.loads(r.read().decode())
        except Exception as e:
            if attempt == 2:
                print(f"  FAIL {path}: {e}", file=sys.stderr)
                return None
            time.sleep(1.5 * (attempt + 1))


def get_all_tasks(project_id):
    out, page = [], 1
    while True:
        data = fetch("/projects/api/v3/tasks.json", {
            "projectIds": project_id,
            "pageSize": 250,
            "page": page,
            "includeCompletedTasks": "true",
        })
        if not data:
            break
        tasks = data.get("tasks", [])
        out.extend(tasks)
        if len(tasks) < 250 or page > 10:
            break
        page += 1
    return out


def get_time_entries(project_id, start_date, end_date):
    out, page = [], 1
    while True:
        data = fetch(f"/projects/api/v3/projects/{project_id}/time.json", {
            "startDate": start_date,
            "endDate": end_date,
            "pageSize": 500,
            "page": page,
        })
        if not data:
            break
        entries = data.get("timelogs", data.get("timeEntries", []))
        out.extend(entries)
        if len(entries) < 500 or page > 10:
            break
        page += 1
    return out


def get_project_meta(project_id):
    data = fetch(f"/projects/api/v3/projects/{project_id}.json")
    if not data:
        return {}
    p = data.get("project", {})
    return {
        "id": project_id,
        "createdAt": p.get("createdAt"),
        "startedOn": p.get("startedOn") or p.get("startDate"),
        "lastWorkedOn": p.get("lastWorkedOn"),
        "endsOn": p.get("endsOn"),
        "description": p.get("description", ""),
    }


def pull_client(slug):
    cfg = load_config(slug)
    print(f"[{slug}] starting…")
    today = date.today()
    # Wide pull window — covers "since engagement start" math for clients
    # whose engagements started in 2023/2024.
    start, end = "2023-01-01", today.strftime("%Y-%m-%d")

    projects = cfg["teamwork_projects"]
    all_tasks, all_time, meta_by_id = [], [], {}

    with ThreadPoolExecutor(max_workers=8) as pool:
        task_futs = {pool.submit(get_all_tasks, pid): (pid, name) for pid, name in projects}
        time_futs = {pool.submit(get_time_entries, pid, start, end): (pid, name) for pid, name in projects}
        meta_futs = {pool.submit(get_project_meta, pid): (pid, name) for pid, name in projects}

        for f in as_completed(task_futs):
            pid, name = task_futs[f]
            tasks = f.result() or []
            for t in tasks:
                t["_projectId"] = pid
                t["_projectName"] = name
            all_tasks.extend(tasks)
            print(f"  [{slug}] {name}: {len(tasks)} tasks")
        for f in as_completed(time_futs):
            pid, name = time_futs[f]
            entries = f.result() or []
            for e in entries:
                e["_projectId"] = pid
                e["_projectName"] = name
            all_time.extend(entries)
            print(f"  [{slug}] {name}: {len(entries)} time entries")
        for f in as_completed(meta_futs):
            pid, name = meta_futs[f]
            meta_by_id[pid] = f.result() or {}

    task_counts = {}
    for t in all_tasks:
        task_counts[t["_projectId"]] = task_counts.get(t["_projectId"], 0) + 1
    project_meta = []
    for pid, name in projects:
        m = meta_by_id.get(pid, {})
        project_meta.append({
            "id": pid, "name": name,
            "task_count": task_counts.get(pid, 0),
            "createdAt": m.get("createdAt"),
            "startedOn": m.get("startedOn"),
            "lastWorkedOn": m.get("lastWorkedOn"),
            "endsOn": m.get("endsOn"),
            "description": m.get("description"),
        })

    out_path = cache_path(slug, "raw")
    with open(out_path, "w") as f:
        json.dump({
            "client": cfg["name"], "slug": slug,
            "monthly_budget": cfg["monthly_budget"],
            "default_engineer_id": cfg["default_engineer_id"],
            "pulled_at": date.today().isoformat(),
            "range": {"start": start, "end": end},
            "projects": project_meta,
            "tasks": all_tasks,
            "time": all_time,
        }, f, default=str)
    print(f"[{slug}] DONE — {len(all_tasks)} tasks, {len(all_time)} time entries -> {out_path}")
    return out_path


if __name__ == "__main__":
    only = sys.argv[1] if len(sys.argv) > 1 else None
    slugs = [only] if only else list_client_slugs()
    for s in slugs:
        pull_client(s)
