# Add a new client to the hub system

End-to-end checklist for onboarding a client. Plan ~30 min for the first time, ~10 min once you're used to it.

## 1. Create the client directory

```bash
SKILL=~/GitHub/Izzy\ Repo/izzy\ skills/client-hub-builder
mkdir -p "$SKILL/clients/<slug>/assets"
```

`<slug>` should be lowercase, no spaces, no hyphens unless the client truly needs one (we use `example-client` not `example-client` because the Netlify site is `example-client-hub.netlify.app`).

## 2. Write `clients/<slug>/config.json`

Copy `clients/example-client/config.json` as a template. Required fields:

- `slug`, `name`, `monthly_budget`
- `default_engineer_id` — Teamwork user ID. Lookup: `Izzy=591361`, `Solange=615325`, `Christopher=591366`. New people: search Teamwork API or check the Team User IDs memory.
- `slack_channel` — `#ls-<client>` convention
- `topbar_initials` — 2 chars, brand-appropriate
- `teamwork_projects` — list of `[project_id, "Project Name"]` pairs. **Pull ALL the client's projects, not just the Ad Hoc one.** See `reference_client_project_mappings.md` memory for the 5 existing clients' lists. For new clients, query Teamwork:
  ```bash
  curl -s -u "$TEAMWORK_API_KEY:x" "https://{TEAMWORK_SUBDOMAIN}.teamwork.com/projects/api/v3/projects.json?searchTerm=<ClientName>"
  ```
- `qbr_url` — only if a standalone QBR site exists at `<slug>-qbr.netlify.app`. Else `null`.
- `fireflies_meeting_search` — keyword that matches the recurring sync meeting title in Fireflies.
- `deploy` — leave `github_repo`, `netlify_site_id`, `netlify_url` as `null` initially. Filled in step 5.

## 3. Drop in client logos (optional but recommended)

```bash
cp /path/to/client-logo.svg     "$SKILL/clients/<slug>/assets/<slug>-logo.svg"
cp /path/to/client-logo-white.svg "$SKILL/clients/<slug>/assets/<slug>-logo-white.svg"
```

Then in `config.json`:
```json
"logo_white": "shared/<slug>-logo-white.svg",
"logo_color": "shared/<slug>-logo.svg"
```

If no white variant exists, derive one from the color logo by replacing the dark fill with `#fffbff` (typical for wordmarks):
```bash
sed 's/fill:#101820/fill:#fffbff/g; s/fill="#101820"/fill="#fffbff"/g' \
  <slug>-logo.svg > <slug>-logo-white.svg
```

## 4. Build locally

```bash
python3 scripts/refresh_data.py <slug>      # no push, builds to ~/GitHub/Izzy Repo/leanscale-hub/<slug>/
cd ~/GitHub/Izzy\ Repo
python3 -m http.server 8765
# open http://localhost:8765/leanscale-hub/<slug>/
```

Click through home, hours, projects, roadmap, weekly. Confirm hours match what you expect.

## 5. Initial deploy (one-time)

See `deploy.md` for the full procedure. TL;DR:

```bash
cd ~/GitHub/Izzy\ Repo/leanscale-hub/<slug>
git init -b main
gh repo create <your-github-org>/<slug>-hub --private --source=. --push \
  --description="your-org client hub for <Name>"

# Then create Netlify site linked to the repo:
curl -X POST "https://api.netlify.com/api/v1/<your-netlify-team-slug>/sites" \
  -H "Authorization: Bearer $NETLIFY_AUTH_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "<slug>-hub",
    "repo": {
      "provider": "github",
      "repo": "<your-github-org>/<slug>-hub",
      "branch": "main",
      "private": true,
      "installation_id": <your-github-install-id>
    }
  }'
```

Save the returned `id` (Netlify site ID) and `default_domain` back into `config.json` under `deploy`.

## 6. Populate extras (weekly meeting + project descriptions)

Edit `clients/<slug>/extras.json`. Minimum useful content:

```json
{
  "weeklyMeeting": {
    "title": "your-org / <Client> Sync",
    "cadence": "Weekly · Tuesdays · 4 PM ET",
    "nextDate": "2026-05-05",
    "nextTimeLabel": "Tuesday, May 5 · 4:00 PM ET",
    "zoomUrl": "https://us06web.zoom.us/j/...",
    "calendarLink": "https://www.google.com/calendar/event?eid=..."
  },
  "clientTeam": [
    { "name": "...", "role": "...", "initials": "..", "type": "Required",
      "avatarColor": "#642585" }
  ],
  "projectDescriptions": {
    "Project Name From Teamwork": "1-2 sentence description of what this workstream is about."
  }
}
```

Pull weekly meeting attendees from the Google Calendar invite (`mcp__claude_ai_Google_Calendar__list_events` with the meeting title as `fullText`).

For weekly topics / asks / shipped → use `refresh_weekly.py` after a sync call (see `automation.md`).

## 7. Save the client hub memory file

Create `.claude/projects/-Users-isabellenavin-GitHub/memory/project_hub_<slug>.md` modeled after `project_hub_acton.md`. Add a one-line entry to `MEMORY.md`.

## 8. Final commit

```bash
cd ~/GitHub/Izzy\ Repo/izzy\ skills/client-hub-builder
git add clients/<slug>
git commit -m "Add <Client> client hub config"
```
