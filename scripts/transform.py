#!/usr/bin/env python3
"""Transform raw Teamwork pull JSON into a hub data file (window.HUB_DATA = {...}).

Usage:
  python3 transform.py [<slug>]

Reads .cache/{slug}.json, writes .cache/{slug}.js with the shape consumed by
the hub HTML (matches the DemoClient template's data contract).
"""

import json
import os
import sys
from collections import Counter, defaultdict
from datetime import date, datetime, timedelta

_TEAMWORK_SUBDOMAIN = os.environ.get("TEAMWORK_SUBDOMAIN", "<your-subdomain>")
_TW_BASE = f"https://{_TEAMWORK_SUBDOMAIN}.teamwork.com"


from _lib import (
    list_client_slugs, load_config, load_extras, cache_path,
    team_member, stage_name, project_colors, active_stages,
)

PROJECT_COLORS = project_colors()


def user_name(user_id):
    """Return the display name for a Teamwork user ID, or 'Unassigned'."""
    m = team_member(user_id)
    return m.get("name", "Unassigned")


def parse_iso(s):
    if not s:
        return None
    try:
        return datetime.fromisoformat(s.replace("Z", "+00:00")).date()
    except Exception:
        return None


def first_six_months_back(today):
    out = []
    for i in range(5, -1, -1):
        y, m = today.year, today.month - i
        while m <= 0:
            m += 12; y -= 1
        first = date(y, m, 1)
        last = date(y, 12, 31) if m == 12 else date(y, m + 1, 1) - timedelta(days=1)
        out.append((f"{y:04d}-{m:02d}", first, last))
    return out


def transform(slug):
    raw_path = cache_path(slug, "raw")
    if not raw_path.exists():
        sys.exit(f"ERROR: no raw pull at {raw_path} — run pull_teamwork.py {slug} first")
    with open(raw_path) as f:
        raw = json.load(f)
    cfg = load_config(slug)
    extras = load_extras(slug)

    today = date.today()
    monthly_budget = raw["monthly_budget"]
    tasks = raw["tasks"]
    time_entries = raw["time"]
    project_meta_in = raw.get("projects", [])

    # --- Engagement start (earliest project start in Teamwork) ---
    start_dates = []
    for pm in project_meta_in:
        for k in ("startedOn", "createdAt"):
            d = parse_iso(pm.get(k))
            if d:
                start_dates.append(d)
    engagement_start = min(start_dates) if start_dates else parse_iso(raw.get("range", {}).get("start"))
    engagement_start_str = engagement_start.isoformat() if engagement_start else ""

    # --- Hours by month (last 6) ---
    months = first_six_months_back(today)
    hours_by_month = []
    for label, first, last in months:
        total_min = sum(
            te.get("minutes", 0)
            for te in time_entries
            if (d := parse_iso(te.get("timeLogged") or te.get("dateCreated"))) and first <= d <= last
        )
        partial = (label == months[-1][0])
        hours_by_month.append({
            "month": label, "hours": round(total_min / 60), "budget": monthly_budget,
            **({"partial": True} if partial else {}),
        })
    hours_mtd = hours_by_month[-1]["hours"]

    # --- QTD + all-time ---
    quarter_start_dt = date(today.year, ((today.month - 1) // 3) * 3 + 1, 1)
    qtd_min = sum(te.get("minutes", 0) for te in time_entries
                  if (d := parse_iso(te.get("timeLogged") or te.get("dateCreated"))) and d >= quarter_start_dt)
    alltime_min = sum(te.get("minutes", 0) for te in time_entries
                      if parse_iso(te.get("timeLogged") or te.get("dateCreated")))
    hours_qtd = round(qtd_min / 60)
    hours_alltime = round(alltime_min / 60)
    months_since = max(1, (today.year - engagement_start.year) * 12 + (today.month - engagement_start.month) + 1) if engagement_start else 1
    avg_per_month = round(hours_alltime / months_since) if months_since else 0

    # --- Hours by category (Month / Quarter / YTD pie chart datasets) ---
    def cat(filter_fn):
        proj_min = defaultdict(int)
        for te in time_entries:
            d = parse_iso(te.get("timeLogged") or te.get("dateCreated"))
            if d and filter_fn(d):
                proj_min[te["_projectName"]] += te.get("minutes", 0)
        return [
            {"category": pname, "hours": round(mins / 60), "color": PROJECT_COLORS[i % len(PROJECT_COLORS)]}
            for i, (pname, mins) in enumerate(sorted(proj_min.items(), key=lambda x: -x[1])) if mins
        ]
    month_start_dt = date(today.year, today.month, 1)
    year_start_dt = date(today.year, 1, 1)
    hours_by_category = {
        "month":   cat(lambda d: d >= month_start_dt),
        "quarter": cat(lambda d: d >= quarter_start_dt),
        "ytd":     cat(lambda d: d >= year_start_dt),
    }

    # --- Tasks ---
    month_start = date(today.year, today.month, 1)
    year_start = date(today.year, 1, 1)
    tasks_mtd = tasks_qtd = tasks_ytd = 0
    completed_recent = []
    completed_30 = today - timedelta(days=30)
    for t in tasks:
        if t.get("status") != "completed":
            continue
        cd = parse_iso(t.get("completedAt"))
        if not cd: continue
        if cd >= month_start: tasks_mtd += 1
        if cd >= quarter_start_dt: tasks_qtd += 1
        if cd >= year_start: tasks_ytd += 1
        if cd >= completed_30: completed_recent.append((cd, t))
    completed_recent.sort(key=lambda x: x[0], reverse=True)

    six_weeks_ago = today - timedelta(weeks=6)
    velocity = round(sum(1 for t in tasks if t.get("status") == "completed"
                          and (cd := parse_iso(t.get("completedAt"))) and cd >= six_weeks_ago) / 6)

    # Active tasks — strictly stages in active_stages() ('On Deck' + 'In Progress'
    # by default). Excludes Grooming, Waiting on Customer, Delivered, Done,
    # On Hold, Internal Review, AND tasks with stageId 0 / no workflowStages
    # (those exist in Teamwork but aren't placed on the board — they were
    # silently inflating the active list when defaulted to 'On Deck').
    ACTIVE = set(active_stages())
    active_tasks = []
    for t in tasks:
        if t.get("status") == "completed" or t.get("isArchived"):
            continue
        ws = t.get("workflowStages") or []
        stage_id = ws[0].get("stageId") if ws else None
        # Skip the stageId-0 sentinel explicitly (means "not on the board")
        if stage_id == 0 or stage_id is None:
            continue
        stage = stage_name(stage_id)
        if stage not in ACTIVE:
            continue
        owner_ids = [a.get("id") for a in t.get("assignees", []) if a.get("type") == "users"]
        owner = user_name(owner_ids[0]) if owner_ids else "Unassigned"
        active_tasks.append({
            "id": t["id"], "name": t["name"], "owner": owner,
            "project": t["_projectName"],
            "due": t.get("dueDate", "")[:10] if t.get("dueDate") else "",
            "stage": stage,
            "_due_sort": t.get("dueDate") or "9999",
        })
    active_tasks.sort(key=lambda x: x["_due_sort"])
    for t in active_tasks: del t["_due_sort"]
    active_tasks = active_tasks[:30]

    tasks_completed_recent = []
    for cd, t in completed_recent[:10]:
        owner_ids = [a.get("id") for a in t.get("assignees", []) if a.get("type") == "users"]
        owner = user_name(owner_ids[0]) if owner_ids else "Unassigned"
        task_min = sum(te.get("minutes", 0) for te in time_entries if te.get("taskId") == t["id"])
        tasks_completed_recent.append({
            "id": t["id"], "name": t["name"], "owner": owner,
            "project": t["_projectName"],
            "completed": cd.isoformat(),
            "hours": round(task_min / 60, 1) if task_min else 0,
        })

    # --- Projects (sorted by lastWorkedOn desc; PM project last) ---
    project_groups = defaultdict(list)
    for t in tasks:
        project_groups[(t["_projectId"], t["_projectName"])].append(t)

    project_meta_by_id = {pm["id"]: pm for pm in project_meta_in}

    def recency_key(item):
        (pid, pname), ptasks = item
        meta = project_meta_by_id.get(pid, {})
        last = parse_iso(meta.get("lastWorkedOn"))
        if not last:
            project_dates = [parse_iso(te.get("timeLogged") or te.get("dateCreated"))
                              for te in time_entries if te.get("_projectId") == pid]
            project_dates = [d for d in project_dates if d]
            if project_dates: last = max(project_dates)
        if not last:
            task_updates = [parse_iso(t.get("updatedAt") or t.get("dateUpdated")) for t in ptasks]
            task_updates = [d for d in task_updates if d]
            if task_updates: last = max(task_updates)
        is_pm = "Project Management" in pname or pname.endswith(" - Project Management")
        return (0 if is_pm else 1, last or date(1970, 1, 1))

    projects_out = []
    for i, ((pid, pname), ptasks) in enumerate(sorted(project_groups.items(), key=recency_key, reverse=True)):
        completed_count = sum(1 for t in ptasks if t.get("status") == "completed")
        progress = round(100 * completed_count / len(ptasks)) if ptasks else 0
        non_complete = [t for t in ptasks if t.get("status") != "completed"]
        is_pm = "Project Management" in pname or pname.endswith(" - Project Management")
        status = "complete" if not non_complete else "active"
        owner_counter = Counter()
        for t in ptasks:
            for a in t.get("assignees", []):
                if a.get("type") == "users":
                    owner_counter[a["id"]] += 1
        owner_id = owner_counter.most_common(1)[0][0] if owner_counter else cfg["default_engineer_id"]
        owner = (team_member(owner_id).get('name', 'Unassigned'))
        end_dates = [parse_iso(t.get("dueDate")) for t in ptasks if parse_iso(t.get("dueDate"))]
        end = max(end_dates).isoformat() if end_dates else ""
        milestones = []
        for t in ptasks[:6]:
            md = parse_iso(t.get("dueDate")) or parse_iso(t.get("completedAt"))
            if md:
                milestones.append({"date": md.isoformat(), "label": t["name"][:60], "taskId": t["id"]})
        milestones.sort(key=lambda m: m["date"])
        milestones = milestones[:4]

        meta = project_meta_by_id.get(pid, {})
        desc = (extras.get("projectDescriptions") or {}).get(pname, "") or (meta.get("description") or "")
        last_worked = meta.get("lastWorkedOn") or ""
        if not last_worked:
            project_dates = [parse_iso(te.get("timeLogged") or te.get("dateCreated"))
                              for te in time_entries if te.get("_projectId") == pid]
            project_dates = [d for d in project_dates if d]
            if project_dates: last_worked = max(project_dates).isoformat()
        proj_start = (meta.get("startedOn") or meta.get("createdAt") or "")[:10]
        projects_out.append({
            "id": f"p-{pid}", "teamworkProjectId": pid, "name": pname, "owner": owner,
            "start": proj_start, "end": (end or "")[:10],
            "lastWorkedOn": last_worked[:10] if last_worked else "",
            "color": PROJECT_COLORS[i % len(PROJECT_COLORS)],
            "status": status, "progress": progress, "description": desc,
            "outputApp": None, "milestones": milestones, "isPM": is_pm,
            "taskCount": len(ptasks), "completedCount": completed_count,
        })

    active_count = sum(1 for p in projects_out if p["status"] == "active" and not p.get("isPM"))
    completed_count_alltime = sum(1 for p in projects_out if p["status"] == "complete" and not p.get("isPM"))

    # --- Activity feed (recent completions) ---
    activity = []
    for cd, t in completed_recent[:5]:
        owner_ids = [a.get("id") for a in t.get("assignees", []) if a.get("type") == "users"]
        owner = user_name(owner_ids[0]) if owner_ids else "Someone"
        days = (today - cd).days
        time_label = f"{days} days ago" if days > 1 else ("yesterday" if days == 1 else "today")
        activity.append({
            "icon": "check-circle-2",
            "text": f"<b>{owner}</b> completed <a href=\"{_TW_BASE}/app/tasks/{t['id']}\" target=\"_blank\">{t['name'][:80]}</a>",
            "time": time_label,
        })

    # --- Team (Izzy first, default engineer second, Cameron third) ---
    team = [
        team_member(591361),                       # Izzy
        team_member(cfg["default_engineer_id"]),   # default engineer
        team_member("cameron"),                    # Cameron — Partner
    ]

    out = {
        "client": {
            "name": cfg["name"], "tagline": cfg.get("tagline", ""),
            "quarter": "Q2 2026", "asOf": today.isoformat(),
            "engagementStart": engagement_start_str,
            "monthsSinceStart": months_since,
            "monthlyBudgetHours": monthly_budget,
            "slackChannel": cfg["slack_channel"],
            "slackUrl": f"https://leanscale.slack.com/archives/{cfg['slack_channel'].lstrip('#')}",
            "primaryContact": "", "primaryContactInitials": "",
            "executiveSponsor": "",
            "teamworkProjectId": projects_out[0]["teamworkProjectId"] if projects_out else None,
            "teamworkProjectUrl": f"{_TW_BASE}/app/projects/{projects_out[0]['teamworkProjectId']}" if projects_out else "",
        },
        "team": team,
        "clientTeam": extras.get("clientTeam", []),
        "weeklyMeeting": extras.get("weeklyMeeting"),
        "weeklyTopics": extras.get("weeklyTopics", []),
        "weeklyAsks": extras.get("weeklyAsks", []),
        "weeklyShipped": extras.get("weeklyShipped", []),
        "weeklyBiggestWin": extras.get("weeklyBiggestWin", ""),
        "stats": {
            "hoursMonthToDate": hours_mtd,
            "hoursQuarterToDate": hours_qtd,
            "hoursAllTime": hours_alltime,
            "hoursAvgPerMonth": avg_per_month,
            "hoursBudget": monthly_budget,
            "tasksActive": len(active_tasks),
            "tasksWaitingOnYou": sum(1 for t in active_tasks if t["stage"] == "Waiting on Customer"),
            "tasksCompletedMTD": tasks_mtd,
            "tasksCompletedQTD": tasks_qtd,
            "tasksCompletedYTD": tasks_ytd,
            "projectsActive": active_count,
            "projectsCompletedMTD": 0,
            "projectsCompletedYTD": completed_count_alltime,
            "projectsCompletedAllTime": completed_count_alltime,
            "avgWeeklyVelocity": velocity,
            "nextMilestone": ({
                "title": active_tasks[0]["name"], "date": active_tasks[0]["due"],
                "project": active_tasks[0]["project"],
                "teamworkUrl": f"{_TW_BASE}/app/tasks/{active_tasks[0]['id']}",
            } if active_tasks else None),
        },
        "hoursByMonth": hours_by_month,
        "hoursByCategory": hours_by_category,
        "projects": projects_out,
        "tasksActive": active_tasks,
        "tasksCompletedRecent": tasks_completed_recent,
        "activity": activity,
        "apps": [],  # populated per-client when real deliverables ship
        "requestsRecent": [],
    }
    return out


def main():
    only = sys.argv[1] if len(sys.argv) > 1 else None
    slugs = [only] if only else list_client_slugs()
    for slug in slugs:
        data = transform(slug)
        var_name = slug.upper().replace("-", "_")
        js = f"/* {data['client']['name']} — auto-generated. Source of truth: your Teamwork instance */\n\n"
        js += f"window.{var_name} = {json.dumps(data, indent=2, default=str)};\n"
        js += f"\nwindow.{var_name}.teamworkTaskUrl = (id) => `{_TW_BASE}/app/tasks/${{id}}`;\n"
        js += f"window.HUB_DATA = window.{var_name};\n"
        out_path = cache_path(slug, "js")
        with open(out_path, "w") as f:
            f.write(js)
        print(f"[{slug}] wrote {out_path}  ({data['stats']['hoursMonthToDate']}h MTD, {len(data['projects'])} projects, {data['stats']['tasksActive']} active tasks)")


if __name__ == "__main__":
    main()
