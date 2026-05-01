# Troubleshooting

## "Hours look wrong / under-counted"

**Cause:** missing projects in `config.json` → `teamwork_projects`. Most clients have 5-10+ Teamwork projects (not just Ad Hoc).

**Fix:** query Teamwork for everything matching the client name:
```bash
curl -s -u "$TEAMWORK_API_KEY:x" \
  "https://{TEAMWORK_SUBDOMAIN}.teamwork.com/projects/api/v3/projects.json?searchTerm=<Client>"
```
Add any missing project IDs to `config.json`. Re-pull + rebuild.

Cross-check against `reference_client_project_mappings.md` memory for the canonical list.

## "Roadmap bars are invisible"

**Cause:** project `start` or `end` came through as an ISO timestamp (`2026-02-19T22:39:25Z`) instead of a date. The roadmap JS does `new Date(p.start + 'T00:00:00')` which produces `'YYYY-MM-DDTHH:MM:SSZT00:00:00'` = `Invalid Date` = NaN bar width.

**Fix:** transform.py trims to `YYYY-MM-DD` before storing. If you see this regression, check transform.py wasn't reverted.

## "Hours / Projects / Home stats show DemoClient's old numbers"

**Cause:** the runtime stats patcher didn't run. Check:
- The data file at `/data/<slug>.js` exists and contains `window.HUB_DATA = ...`
- The patcher `<script>` block is present at the bottom of the page (search for `setCounter`)
- No JS errors in the browser console

The pages have hardcoded counter values from the DemoClient template (`data-counter="9"`); the patcher overwrites them at runtime. If the patcher fails to run, you see DemoClient's numbers.

## "Push went to <your-github-org>/Izzy-Repo instead of <your-github-org>/<slug>-hub"

**Cause:** the `<slug>/.git` folder got blown away — usually by a build script that wasn't preserving it, or by an `rm -rf` somewhere. Git then walks up to the parent and uses its remote.

**Fix:**
```bash
cd ~/GitHub/Izzy\ Repo                 # parent
git reset --soft HEAD~1                # undo the misguided commit
git reset                              # unstage
cd leanscale-hub/<slug>                # back into the per-client folder
git init -b main
git remote add origin https://github.com/<your-github-org>/<slug>-hub.git
git fetch origin
git reset --soft origin/main
git add -A
git commit -m "..."
git push --set-upstream origin main
```

**Prevention:** `build_hub.py`'s `copy_template` preserves `{.git, .github, .netlify}` across rebuilds. If you ever see those wiped, that's a regression.

## "refresh_weekly.py: 'no transcripts matched ...'"

**Cause:** the `fireflies_meeting_search` value in `config.json` doesn't match how the Fireflies title is recorded.

**Fix:** look up the actual recurring meeting title in Fireflies, then update the config field. The match is keyword-based, so a substring is fine (e.g. `"Example Client"` matches `"your-org/Act On Sync"`).

## "Claude API extraction returned malformed JSON"

The extraction prompt explicitly says to return JSON-only, no markdown. If a response wraps in code fences, `refresh_weekly.py` already strips them. If it still fails:
- Run with `--dry-run` to see the raw output
- The transcript may be unusually short or noisy — try the previous one manually

## "Live site is 401 / password-protected"

If you set up password protection, you'll need the cookie to view via curl:
```bash
curl -s -c /tmp/cookies.txt -d "password=<your-shared-password>" -X POST \
  "https://<slug>-hub.netlify.app/.netlify/password-protection-cookie"
curl -s -b /tmp/cookies.txt "https://<slug>-hub.netlify.app/"
```

## "Topbar shows 'Example Client engagement' tooltip on a different client"

Build script reads `topbar_title` from `config.json`. Verify the config has the right value, then rebuild.

## "Project descriptions show '—' on the Projects tab"

`extras.json` → `projectDescriptions` map is keyed by EXACT Teamwork project name. Match it character-for-character (e.g. `"Project Valentine"` not `"Project Valentine (Example Client | RevOps)"` — even though Teamwork calls it the latter, the transform strips the suffix when bucketing).

To confirm what name to use, look at `.cache/<slug>.json` → `tasks` → `_projectName`.
