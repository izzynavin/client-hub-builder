# Initial deploy: GitHub repo + Netlify site

One-time per client. After this, every push to `main` auto-deploys.

## Prerequisites

- `gh` CLI authenticated as your GitHub user (`gh auth status`)
- `NETLIFY_AUTH_TOKEN` env var set (<your team> access)
- The client's hub built locally at `~/GitHub/Izzy Repo/leanscale-hub/<slug>/`

## Step 1: GitHub repo

```bash
cd ~/GitHub/Izzy\ Repo/leanscale-hub/<slug>
git init -b main
git add -A
git commit -m "Initial <Client> client hub"
gh repo create <your-github-org>/<slug>-hub --private --source=. --remote=origin --push \
  --description="your-org client hub for <Name> — real-time view of hours, projects, and tasks"
```

Verify: <https://github.com/<your-github-org>/><slug>-hub

## Step 2: Netlify site

The <your team> team's GitHub install ID is `<your-github-install-id>` (already authorized).

```bash
curl -s -X POST "https://api.netlify.com/api/v1/<your-netlify-team-slug>/sites" \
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
  }' | python3 -m json.tool
```

Copy the returned `id` — that's the Netlify site ID. Site auto-deploys within ~30 seconds.

## Step 3: Save IDs back to config

Edit `clients/<slug>/config.json`:

```json
"deploy": {
  "github_repo": "<your-github-org>/<slug>-hub",
  "netlify_site_id": "<id-from-step-2>",
  "netlify_url": "https://<slug>-hub.netlify.app"
}
```

The `refresh_data.py --push` orchestrator reads `github_repo` to know whether a client is deploy-ready. If `null`, push is skipped silently.

## Step 4: Verify

```bash
curl -s -o /dev/null -w "%{http_code}\n" https://<slug>-hub.netlify.app
# Should return 200
```

## Optional: password-protect

```bash
curl -X PATCH "https://api.netlify.com/api/v1/sites/<site-id>" \
  -H "Authorization: Bearer $NETLIFY_AUTH_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"password": "<your-shared-password>"}'
```

(Same convention as the QBR sites. Currently Example Client hub is unprotected per Izzy's directive.)

## Rebuild + redeploy from now on

```bash
cd "/Users/isabellenavin/GitHub/Izzy Repo/leanscale-hub/Leanscale Hub skill"
python3 scripts/refresh_data.py <slug> --push
```

The output folder's `.git`, `.github`, and `.netlify` are preserved across rebuilds — never blown away.

## Pitfalls

- **Don't `netlify deploy` from your laptop.** Always push to GitHub and let auto-deploy run. (Memory: `feedback_netlify_deploy_via_github.md`.)
- **Don't push to `main` of the parent `Izzy Repo`** — those commits don't have `workflow` scope and will fail. Always push from the per-client output folder.
- **Don't skip the wide pull window.** `pull_teamwork.py` pulls from 2023-01-01 so all-time hour math is right. Narrowing the window will under-report.
