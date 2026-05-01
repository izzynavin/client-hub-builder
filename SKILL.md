---
name: client-hub-builder
description: Build and maintain per-client Client Hub sites — a private, always-fresh dashboard of hours, projects, tasks, weekly meetings, and roadmap pulled from Teamwork (and optionally Fireflies). Each hub deploys as its own Netlify site (e.g. example-client-hub.netlify.app). Use when adding a new client to the hub system, refreshing existing client data, automating weekly updates from sprint-call transcripts, or troubleshooting a hub. Models the `qbr-builder` skill — same Netlify-via-GitHub deploy pattern, but focused on the always-on operational dashboard rather than per-quarter recaps.
allowed-tools: Bash, Read, Write, Edit
---

# Client Hub Builder

Self-contained skill for the per-client Client Hub system. Each client gets a static site at `{slug}-hub.netlify.app` showing hours, projects, tasks, weekly meeting prep, and roadmap — all driven by live Teamwork data with hand-curated extras layered on top.

## Quick start

```bash
cd "$(skill_path)"  # /Users/isabellenavin/GitHub/Izzy Repo/leanscale-hub/Leanscale Hub skill

# Refresh one client (pull → transform → build, no push)
python3 scripts/refresh_data.py example-client

# Refresh + push to GitHub (Netlify auto-deploys)
python3 scripts/refresh_data.py example-client --push

# Refresh ALL clients
python3 scripts/refresh_data.py --push

# Refresh weekly page from latest Fireflies transcript (Tuesdays after sync)
python3 scripts/refresh_weekly.py example-client --push
```

## Repo layout

```
client-hub-builder/
  SKILL.md                       # this file
  scripts/
    _lib.py                      # paths + config loading helpers
    pull_teamwork.py             # Teamwork API → .cache/{slug}.json
    transform.py                 # raw JSON → .cache/{slug}.js (window.HUB_DATA)
    build_hub.py                 # template + data + per-client config → /leanscale-hub/{slug}/
    refresh_data.py              # orchestrator: pull → transform → build → commit → push
    refresh_weekly.py            # Fireflies transcript → Claude extract → extras → rebuild
  assets/
    _template/                   # DemoClient source template (do not mutate)
  clients/
    example-client/
      config.json                # slug, name, budget, projects, deploy info
      extras.json                # weekly meeting, client team, project descriptions
      assets/                    # per-client logos
    harbinger/, jampack/, patlytics/, rfg/   # same shape per client
  references/
    add-new-client.md            # how to onboard a new client
    automation.md                # cron setup for daily / weekly refresh
    deploy.md                    # initial GitHub + Netlify wiring
    troubleshooting.md           # common issues + fixes
```

## How it works

1. **`pull_teamwork.py`** hits the Teamwork API (basic auth, `TEAMWORK_API_KEY` env var) for every project listed in `clients/{slug}/config.json` → `teamwork_projects`. Wide pull window (since 2023-01-01) so all-time hour math is correct. Pulls tasks, time entries, and project metadata in parallel. Output: `.cache/{slug}.json`.

2. **`transform.py`** turns the raw JSON into a `window.HUB_DATA = {...}` data file the hub HTML consumes. Computes hours by month / quarter / YTD / all-time, sorts projects by `lastWorkedOn` (PM project pinned last), bundles per-client extras (weekly meeting, client team, project descriptions, weekly agenda items). Output: `.cache/{slug}.js`.

3. **`build_hub.py`** clones `assets/_template/` into `~/GitHub/Izzy Repo/leanscale-hub/{slug}/`, drops in the data file, applies per-client patches (string substitution, runtime stat patchers, page-specific JS injectors). Preserves `.git`, `.github`, `.netlify` across rebuilds. Per-client logos copied from `clients/{slug}/assets/` into the output's `shared/`.

4. **`refresh_data.py`** chains the three above + an optional `git commit -am ... && git push`. Cron-friendly. Each per-client output folder is its own GitHub repo (e.g. `<your-github-org>/example-client-hub`) wired to a Netlify site (e.g. `example-client-hub.netlify.app`) for auto-deploy.

5. **`refresh_weekly.py`** is the post-sprint-call automation. Searches Fireflies for the meeting matching `fireflies_meeting_search`, pulls **Fireflies' pre-generated summary** (overview + short_summary + action_items + keywords + outline + shorthand_bullet + bullet_gist — NOT the raw transcript), sends ~2K tokens to **Claude Haiku 4.5** with a structured prompt to restructure into topics / asks / shipped / biggest-win, merges into `clients/{slug}/extras.json`, then triggers `refresh_data.py`. Cost: ~$0.003 per run. Avoids re-doing extraction work Fireflies already did.

## Per-client config (clients/{slug}/config.json)

```json
{
  "slug": "example-client",
  "name": "Example Client",
  "tagline": "B2B marketing automation that scales with you.",
  "monthly_budget": 40,
  "default_engineer_id": 615325,
  "default_engineer_name": "Solange",
  "slack_channel": "#ls-example-client",
  "qbr_url": "https://example-client-qbr.netlify.app",
  "greeting_name": "Example Client",
  "topbar_initials": "AO",
  "topbar_title": "Example Client engagement",
  "logo_white": "shared/example-client-logo-white.svg",
  "logo_color": "shared/example-client-logo.svg",
  "deploy": {
    "github_repo": "<your-github-org>/example-client-hub",
    "netlify_site_id": "5e444d50-5ef1-4be1-80a7-655b0c7093bc",
    "netlify_url": "https://example-client-hub.netlify.app"
  },
  "teamwork_projects": [
    [1180197, "Ad Hoc / Managed Services"],
    [1187025, "Example Client Marketing"]
  ],
  "fireflies_meeting_search": "your-org Example Client Sync"
}
```

## Per-client extras (clients/{slug}/extras.json)

Hand-curated content that supplements the Teamwork-derived data. The `refresh_weekly.py` script overwrites `weeklyTopics` / `weeklyAsks` / `weeklyShipped` / `weeklyBiggestWin` from each new transcript — everything else (`weeklyMeeting`, `clientTeam`, `projectDescriptions`) is human-maintained.

## Required env vars

| Var | For | Required when |
|---|---|---|
| `TEAMWORK_API_KEY` | Teamwork API basic auth | Always |
| `NETLIFY_AUTH_TOKEN` | Initial Netlify site creation only | Onboarding new clients |
| `FIREFLIES_API_KEY` | Fireflies transcript fetch | `refresh_weekly.py` only |
| `ANTHROPIC_API_KEY` | Claude extraction call | `refresh_weekly.py` only |

## Common tasks

**Add a new client** → see [`references/add-new-client.md`](references/add-new-client.md)
**Set up automation (cron)** → see [`references/automation.md`](references/automation.md)
**Initial GitHub + Netlify wiring** → see [`references/deploy.md`](references/deploy.md)
**Something's broken** → see [`references/troubleshooting.md`](references/troubleshooting.md)

## What this skill does NOT do

- Build per-quarter QBR sites — use the `qbr-builder` skill instead.
- Generate apps. The Apps page is empty by design until real client deliverables exist; add them by editing extras or by populating the `apps` array in the per-client data.
