#!/usr/bin/env python3
"""End-to-end data refresh: pull → transform → build → commit → push.

Usage:
  python3 refresh_data.py [<slug>] [--push] [--dry-run]

Cron-friendly. Logs to stdout. Exits non-zero on any step failure.

Without --push, builds locally only (good for testing).
With --push, also commits + pushes the per-client repo (Netlify auto-deploys).
"""

import argparse
import os
import subprocess
import sys
from datetime import datetime
from pathlib import Path

_TEAMWORK_SUBDOMAIN = os.environ.get("TEAMWORK_SUBDOMAIN", "<your-subdomain>")
_TW_BASE = f"https://{_TEAMWORK_SUBDOMAIN}.teamwork.com"


from _lib import list_client_slugs, load_config, output_dir
from pull_teamwork import pull_client
from transform import transform
import build_hub
import json


def commit_and_push(slug, dry_run=False):
    """Commit + push the per-client output repo. Skips if no changes."""
    cfg = load_config(slug)
    repo_name = (cfg.get("deploy") or {}).get("github_repo")
    if not repo_name:
        print(f"  [{slug}] no deploy.github_repo configured — skipping push")
        return False
    out = output_dir(slug)
    git_dir = out / ".git"
    if not git_dir.is_dir():
        print(f"  [{slug}] no .git in {out} — skipping push (run initial deploy manually)")
        return False
    # Check for changes
    status = subprocess.run(["git", "-C", str(out), "status", "--porcelain"],
                             capture_output=True, text=True)
    if not status.stdout.strip():
        print(f"  [{slug}] no changes to commit")
        return False
    if dry_run:
        print(f"  [{slug}] DRY RUN — would commit + push:\n{status.stdout}")
        return True
    today = datetime.now().strftime("%Y-%m-%d %H:%M")
    msg = f"Daily data refresh: {today}\n\nAutomated pull + rebuild via client-hub-builder."
    subprocess.check_call(["git", "-C", str(out), "add", "-A"])
    subprocess.check_call(["git", "-C", str(out), "commit", "-m", msg])
    subprocess.check_call(["git", "-C", str(out), "push"])
    print(f"  [{slug}] pushed to {repo_name}")
    return True


def refresh_one(slug, push=False, dry_run=False):
    print(f"\n{'='*60}\n[{slug}] refresh starting at {datetime.now().isoformat()}\n{'='*60}")
    pull_client(slug)
    data = transform(slug)
    # Write transform output to cache
    var_name = slug.upper().replace("-", "_")
    js = f"/* {data['client']['name']} — auto-generated. Source: your Teamwork instance */\n\n"
    js += f"window.{var_name} = {json.dumps(data, indent=2, default=str)};\n"
    js += f"\nwindow.{var_name}.teamworkTaskUrl = (id) => `{_TW_BASE}/app/tasks/${{id}}`;\n"
    js += f"window.HUB_DATA = window.{var_name};\n"
    from _lib import cache_path
    with open(cache_path(slug, "js"), "w") as f:
        f.write(js)
    build_hub.build(slug)
    if push:
        commit_and_push(slug, dry_run=dry_run)
    print(f"[{slug}] refresh complete")


def main():
    ap = argparse.ArgumentParser(description="Refresh one or all client hubs")
    ap.add_argument("slug", nargs="?", help="Client slug (omit for all)")
    ap.add_argument("--push", action="store_true", help="Commit + push to GitHub (Netlify auto-deploys)")
    ap.add_argument("--dry-run", action="store_true", help="With --push, show what would be pushed without doing it")
    args = ap.parse_args()
    slugs = [args.slug] if args.slug else list_client_slugs()
    failures = []
    for s in slugs:
        try:
            refresh_one(s, push=args.push, dry_run=args.dry_run)
        except Exception as e:
            print(f"[{s}] FAILED: {e}", file=sys.stderr)
            failures.append(s)
    if failures:
        sys.exit(f"\n{len(failures)} client(s) failed: {failures}")
    print(f"\nAll {len(slugs)} client(s) refreshed successfully.")


if __name__ == "__main__":
    main()
