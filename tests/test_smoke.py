#!/usr/bin/env python3
"""Smoke test for the client-hub-builder skill.

Validates structural invariants — the things that would silently break
if a refactor goes sideways. No external API calls, no pytest dependency.

  cd "<skill>" && python3 tests/test_smoke.py

Two modes:
  - structural (default): only checks files / configs / patchers. Always works.
  - build (if a .cache/<slug>.js exists): also runs build_hub on it and
    asserts data shape. Trigger by running `transform.py <slug>` first.
"""

import json
import sys
from pathlib import Path

SKILL_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(SKILL_ROOT / "scripts"))

from _lib import (
    list_client_slugs, load_config, load_team_config, team_member,
    stage_name, project_colors, load_patcher,
    cache_path, output_dir,
)
import build_hub  # noqa


PASS = "\033[32m✓\033[0m"
FAIL = "\033[31m✗\033[0m"

failures = []
checks_run = 0


def check(name, predicate, detail=""):
    global checks_run
    checks_run += 1
    if predicate:
        print(f"  {PASS} {name}")
    else:
        msg = f"{FAIL} {name}" + (f" — {detail}" if detail else "")
        print(f"  {msg}")
        failures.append(name)


def section(title):
    print(f"\n--- {title} ---")


# ============ 1. Skill structure ============
section("Skill structure")

check("clients/_team.json exists",
      (SKILL_ROOT / "clients" / "_team.json").exists())

check("assets/_template/ exists",
      (SKILL_ROOT / "assets" / "_template" / "index.html").exists())

check("assets/patchers/ has 5 .js files",
      len(list((SKILL_ROOT / "assets" / "patchers").glob("*.js"))) == 5)

check("references/ has the 4 docs",
      all((SKILL_ROOT / "references" / f"{n}.md").exists()
          for n in ["add-new-client", "automation", "deploy", "troubleshooting"]))

check("SKILL.md present", (SKILL_ROOT / "SKILL.md").exists())


# ============ 2. Team config ============
section("Team config")

team = load_team_config()
check("team has 'members' map (non-empty)",
      isinstance(team.get("members"), dict) and len(team["members"]) > 0)

check("team has 'stages' map (non-empty)",
      isinstance(team.get("stages"), dict) and len(team["stages"]) > 0)

check("team has 'active_stages.stages' list",
      isinstance(team.get("active_stages", {}).get("stages"), list))

check("team has 'project_colors' list (>= 5)",
      len(project_colors()) >= 5)

check("stage_name(0) -> 'Unstaged'",
      stage_name(0) == "Unstaged")

check("stage_name(unknown) -> 'Unstaged'",
      stage_name(99999) == "Unstaged")

for key, member in team["members"].items():
    if key == "_comment":
        continue
    for field in ("name", "role", "initials", "email", "avatarColor"):
        check(f"  member '{key}' has '{field}'", field in member)


# ============ 3. Per-client configs ============
section("Per-client configs")

slugs = list_client_slugs()
check("found at least one client slug",
      len(slugs) >= 1, f"got {slugs}")

for slug in slugs:
    cfg = load_config(slug)
    for required in ("name", "monthly_budget", "default_engineer_id",
                     "slack_channel", "topbar_initials", "teamwork_projects"):
        check(f"  {slug}: config has '{required}'", required in cfg)
    check(f"  {slug}: teamwork_projects is non-empty list",
          isinstance(cfg.get("teamwork_projects"), list) and len(cfg["teamwork_projects"]) > 0)
    eng_id = cfg.get("default_engineer_id")
    check(f"  {slug}: default_engineer_id={eng_id} exists in team config",
          bool(team_member(eng_id).get("name")),
          f"add engineer {eng_id} to clients/_team.json or change default_engineer_id")


# ============ 4. Patcher .js files load cleanly ============
section("Patchers")

for name in ("index", "hours", "projects", "weekly", "requests"):
    try:
        contents = load_patcher(name)
        check(f"load_patcher('{name}') wraps in <script> tags",
              "<script>" in contents and "</script>" in contents)
    except Exception as e:
        check(f"load_patcher('{name}') succeeds", False, str(e))


# ============ 5. Build output (only if a cache file exists) ============
section("Build output (skipped if no .cache/<slug>.js exists)")

slugs_with_cache = [s for s in slugs if cache_path(s, "js").exists()]
if not slugs_with_cache:
    print(f"  → no cached transforms found. Run `python3 scripts/transform.py <slug>` first to enable.")
else:
    for slug in slugs_with_cache:
        out = output_dir(slug)
        try:
            build_hub.build(slug)
        except Exception as e:
            check(f"  build_hub.build('{slug}')", False, str(e))
            continue
        for page, marker in [
            ("index.html", "Home page patcher"),
            ("pages/hours.html", "Hours page patcher"),
            ("pages/projects.html", "Projects page patcher"),
            ("pages/weekly.html", "Weekly page patcher"),
            ("pages/requests.html", "Requests page patcher"),
        ]:
            page_path = out / page
            if page_path.exists():
                check(f"  {slug}/{page}: patcher injected",
                      marker in page_path.read_text())


# ============ Done ============
print(f"\n{'='*50}")
print(f"Ran {checks_run} checks · {len(failures)} failure(s)")
if failures:
    print(f"\nFailed:")
    for f in failures:
        print(f"  - {f}")
    sys.exit(1)
print("All passed.")
