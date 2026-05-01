"""Shared helpers for the client-hub-builder pipeline.

Single source of truth for paths + per-client config loading. Every other
script imports from here so paths/config are consistent.
"""

import json
import os
import sys
from pathlib import Path

# Skill root = parent of scripts/
SKILL_ROOT = Path(__file__).resolve().parent.parent
TEMPLATE_DIR = SKILL_ROOT / "assets" / "_template"
CLIENTS_DIR = SKILL_ROOT / "clients"

# Where built hub folders live. Override via CLIENT_HUBS_OUTPUT env var.
DEFAULT_OUTPUT = Path(os.environ.get(
    "CLIENT_HUBS_OUTPUT",
    str(Path.home() / "GitHub" / "Izzy Repo" / "leanscale-hub"),
))

# Where raw Teamwork pulls + transformed JS files cache. Defaults to a hidden
# .cache/ inside the skill so the skill stays self-contained.
CACHE_DIR = Path(os.environ.get(
    "CLIENT_HUBS_CACHE",
    str(SKILL_ROOT / ".cache"),
))


def list_client_slugs():
    """Return all client slugs (subdirectories under clients/)."""
    if not CLIENTS_DIR.is_dir():
        return []
    return sorted(p.name for p in CLIENTS_DIR.iterdir() if p.is_dir() and (p / "config.json").exists())


def load_config(slug: str) -> dict:
    """Load config.json for a given client slug."""
    cfg_path = CLIENTS_DIR / slug / "config.json"
    if not cfg_path.exists():
        sys.exit(f"ERROR: no client config at {cfg_path}")
    with open(cfg_path) as f:
        return json.load(f)


def load_extras(slug: str) -> dict:
    """Load per-client extras (weekly meeting, agenda topics, etc.)."""
    extras_path = CLIENTS_DIR / slug / "extras.json"
    if extras_path.exists():
        with open(extras_path) as f:
            return json.load(f)
    return {}


def write_extras(slug: str, extras: dict) -> None:
    extras_path = CLIENTS_DIR / slug / "extras.json"
    with open(extras_path, "w") as f:
        json.dump(extras, f, indent=2, ensure_ascii=False)


def output_dir(slug: str) -> Path:
    return DEFAULT_OUTPUT / slug


def cache_path(slug: str, kind: str) -> Path:
    """kind: 'raw' (the Teamwork pull JSON) or 'js' (the generated data file)."""
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    if kind == "raw":
        return CACHE_DIR / f"{slug}.json"
    if kind == "js":
        return CACHE_DIR / f"{slug}.js"
    raise ValueError(f"unknown cache kind: {kind}")


def assets_dir(slug: str) -> Path:
    return CLIENTS_DIR / slug / "assets"


_team_cache = None


def load_team_config() -> dict:
    """Load shared your-org team identity (members, stages, colors).
    Cached after first load. Members keyed by stringified Teamwork user ID
    (or 'cameron' for non-Teamwork members)."""
    global _team_cache
    if _team_cache is None:
        with open(CLIENTS_DIR / "_team.json") as f:
            _team_cache = json.load(f)
    return _team_cache


def team_member(key) -> dict:
    """Look up a team member by Teamwork user ID (int or str) or string-key."""
    members = load_team_config()["members"]
    return members.get(str(key), {})


def stage_name(stage_id) -> str:
    """Map a Teamwork stageId to its human-readable name. Unknown / missing
    stages map to 'Unstaged' (NOT 'On Deck' — that would silently inflate
    the active-tasks count with tasks that haven't been placed on the board)."""
    if stage_id is None:
        return "Unstaged"
    return load_team_config()["stages"].get(str(stage_id), "Unstaged")


def active_stages() -> list:
    """Stages that count as actively being worked (used to filter tasksActive)."""
    return load_team_config().get("active_stages", {}).get("stages", ["On Deck", "In Progress"])


def project_colors() -> list:
    return load_team_config()["project_colors"]


def load_patcher(name: str) -> str:
    """Load a patcher .js file from assets/patchers/ as a string for injection.
    Returns it wrapped in <script> tags ready to splice into HTML."""
    p = SKILL_ROOT / "assets" / "patchers" / f"{name}.js"
    if not p.exists():
        raise FileNotFoundError(f"patcher not found: {p}")
    return f"<script>\n{p.read_text()}</script>\n"
