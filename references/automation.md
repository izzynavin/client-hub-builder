# Automation setup

Two cron jobs cover the common case:

| Job | Cadence | What it does | Cost |
|---|---|---|---|
| Daily data refresh | 6 AM daily | `refresh_data.py --push` for all clients (pulls fresh Teamwork, rebuilds, pushes) | $0 |
| Weekly transcript pull | After each sprint call | `refresh_weekly.py <slug> --push` (Fireflies → Claude → extras → rebuild) | ~$0.20-0.50/run |

## Option A: Local launchd (macOS, simplest)

Create `~/Library/LaunchAgents/com.leanscale.hub-daily.plist`:

```xml
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN"
  "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
  <key>Label</key><string>com.leanscale.hub-daily</string>
  <key>ProgramArguments</key>
  <array>
    <string>/usr/bin/env</string>
    <string>bash</string>
    <string>-lc</string>
    <string>cd "/Users/isabellenavin/GitHub/Izzy Repo/leanscale-hub/Leanscale Hub skill" &amp;&amp; /opt/homebrew/bin/python3 scripts/refresh_data.py --push &gt;&gt; /tmp/hub-refresh.log 2&gt;&amp;1</string>
  </array>
  <key>StartCalendarInterval</key>
  <dict>
    <key>Hour</key><integer>6</integer>
    <key>Minute</key><integer>0</integer>
  </dict>
  <key>StandardOutPath</key><string>/tmp/hub-daily-out.log</string>
  <key>StandardErrorPath</key><string>/tmp/hub-daily-err.log</string>
  <key>EnvironmentVariables</key>
  <dict>
    <key>TEAMWORK_API_KEY</key><string>YOUR_KEY_HERE</string>
  </dict>
</dict>
</plist>
```

Load:
```bash
launchctl load ~/Library/LaunchAgents/com.leanscale.hub-daily.plist
launchctl list | grep leanscale
```

For the weekly job, create a separate plist per client (e.g. `com.leanscale.hub-weekly-example-client.plist`) with `StartCalendarInterval` matching the day/time after the sync (e.g. Tuesday 21:00 for the Example Client 4 PM Phoenix sync that ends ~5 PM Phoenix = 8 PM ET).

## Option B: GitHub Actions (cloud, no laptop required)

Create `.github/workflows/hub-refresh.yml` in this skill's repo:

```yaml
name: Hub data refresh
on:
  schedule:
    - cron: '0 13 * * *'   # 6 AM Pacific = 13:00 UTC
  workflow_dispatch:
jobs:
  refresh:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with: { python-version: '3.11' }
      - run: python3 scripts/refresh_data.py --push
        env:
          TEAMWORK_API_KEY: ${{ secrets.TEAMWORK_API_KEY }}
          GITHUB_TOKEN: ${{ secrets.GH_PAT }}   # needs push perms on each example-client-hub etc.
```

This requires a personal access token (PAT) with `repo` scope on the per-client repos, stored as a GitHub Actions secret.

## Option C: Manual (current state)

Just run the commands. No cron yet.

```bash
cd "/Users/isabellenavin/GitHub/Izzy Repo/leanscale-hub/Leanscale Hub skill"
python3 scripts/refresh_data.py --push          # daily-style refresh
python3 scripts/refresh_weekly.py example-client --push  # after a sprint call
```

## Recommended starting point

1. Run **manual** for a week to confirm the pipeline behaves.
2. Add **Option A** for the daily refresh.
3. Hand-trigger `refresh_weekly.py` after each sync call until you trust the extraction quality.
4. Once trusted, add a per-client launchd job for `refresh_weekly.py`.

## Cost notes

- Teamwork API: free.
- Netlify deploys: free up to plan limits (we're on Pro for `<your-netlify-team-slug>`).
- Claude API for `refresh_weekly`: uses Fireflies' pre-generated summary (`overview` + `short_summary` + `action_items` + `keywords` + `outline` + `shorthand_bullet` + `bullet_gist`, ~8K chars / ~2K tokens) sent to **Haiku 4.5** for restructuring. ~$0.003/run. 5 clients × weekly ≈ **$0.06/month** for the whole roster. (Earlier estimate of $7/month was based on raw-transcript-to-Sonnet — that approach was 30x more expensive and lower-quality because it bypassed Fireflies' already-filtered summary + explicit action items.)
- Fireflies API: free tier sufficient for transcript fetches.
