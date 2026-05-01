# Client Hub Builder

Build and maintain per-client status hubs — a private, always-fresh dashboard per client showing hours, projects, tasks, weekly meeting prep, and roadmap. Pulled from Teamwork (and optionally Fireflies for weekly agenda extraction). Each hub deploys as its own Netlify site (e.g. `acme-hub.netlify.app`).

Built as a Claude Code skill. Works without Claude too — the scripts are plain Python with no external dependencies beyond Python 3.10+ stdlib.

![Architecture](docs/architecture.png) <!-- optional -->

## What you get

- One static site per client showing:
  - Home: hours MTD/QTD/YTD/all-time, active projects, velocity, team
  - Hours: monthly trend, by-project pie chart with month/quarter/YTD toggle
  - Projects: each Teamwork sub-project with its active tasks (strict On Deck + In Progress filter)
  - Roadmap: timeline Gantt with milestone dots
  - Weekly: next sprint call meeting card, prep topics, asks, last-week recap
  - Apps: deliverables you've shipped (links to Looms, dashboards, docs, etc.)
- Auto-refresh from Teamwork on a cron
- Auto-update weekly page from Fireflies sync transcripts via Claude Haiku (~$0.003/run)

## Quick start

```bash
git clone <this-repo> client-hub-builder
cd client-hub-builder

# 1. Install env (no pip dependencies — just Python 3.10+)
cp .env.example .env
# Edit .env with your Teamwork API key, subdomain, GitHub org, etc.

# 2. Update the team config for YOUR team
$EDITOR clients/_team.json

# 3. Configure your first client
cp -r clients/example-client clients/<your-client-slug>
$EDITOR clients/<your-client-slug>/config.json
$EDITOR clients/<your-client-slug>/extras.json

# 4. Build it
source .env
python3 scripts/refresh_data.py <your-client-slug>

# 5. Deploy (one-time, see references/deploy.md)
cd ~/path/to/leanscale-hub-output/<your-client-slug>
git init -b main && git add -A && git commit -m "init"
gh repo create <your-org>/<your-client-slug>-hub --private --source=. --push
# Then create a Netlify site linked to that repo

# 6. Refresh on demand
python3 scripts/refresh_data.py <your-client-slug> --push    # rebuilds + auto-deploys
python3 scripts/refresh_weekly.py <your-client-slug> --push  # post-sprint-call: pulls Fireflies → updates weekly
```

## Why this exists

Most agencies and consulting firms have the same problem: clients ask "where do we stand?" and the answer lives in Teamwork (or whatever PM tool), Fireflies, Slack, and three different docs. This builds a single shareable per-client URL that always reflects the truth.

We built it after running the pattern manually for 5 clients. The skill captures the pipeline so you can stand up a new client hub in ~10 minutes.

## Required external services

- **Teamwork** (`teamwork.com`) — project management. Free tier works for read-only API access.
- **GitHub** — to host each per-client output repo.
- **Netlify** — to auto-deploy each per-client repo. Pro plan recommended for password protection.
- **Fireflies.ai** (optional) — only needed if you want auto-extracted weekly agendas from sync calls.
- **Anthropic API** (optional) — only needed for `refresh_weekly.py` (uses Claude Haiku, ~$0.003 per run).

See `.env.example` for the env vars you need.

## Layout

```
.
├── SKILL.md              # entry point if used as a Claude Code skill
├── README.md             # you are here
├── .env.example          # required env vars
├── scripts/              # the build pipeline (Python 3, stdlib only)
│   ├── _lib.py
│   ├── pull_teamwork.py
│   ├── transform.py
│   ├── build_hub.py
│   ├── refresh_data.py     # orchestrator: pull → transform → build → commit → push
│   └── refresh_weekly.py   # Fireflies → Claude → extras → rebuild
├── clients/
│   ├── _team.json          # YOUR team (members, stage map, color palette)
│   └── example-client/     # template — copy and rename for each new client
│       ├── config.json
│       ├── extras.json
│       └── assets/
├── assets/
│   ├── _template/          # the static site template (the hub UI)
│   └── patchers/           # per-page JS injectors (data binding)
├── tests/test_smoke.py     # 80+ check structural smoke test, runs in <2s
└── references/             # how-to docs
    ├── add-new-client.md
    ├── automation.md       # cron / GitHub Actions setup
    ├── deploy.md           # initial GitHub + Netlify wiring
    └── troubleshooting.md  # common issues + fixes
```

## License

MIT. See [LICENSE](LICENSE).

## Credits

Built by [LeanScale](https://leanscale.team) for our managed-services GTM clients. Open-sourced because most of the value is in the architecture and patcher pattern, which is generic.
