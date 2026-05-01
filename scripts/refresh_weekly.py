#!/usr/bin/env python3
"""Refresh a client's weekly page from the latest sprint-call transcript.

Pulls the most recent Fireflies transcript matching the client's
fireflies_meeting_search query, sends it to Claude API to extract
structured agenda content (topics / asks / shipped / biggestWin), merges
into clients/{slug}/extras.json, then triggers a full refresh_data run.

Usage:
  python3 refresh_weekly.py <slug> [--push] [--dry-run]

Requires:
  FIREFLIES_API_KEY  — for transcript fetch
  ANTHROPIC_API_KEY  — for the extraction call

Cost: ~$0.20-0.50 per run (Claude Sonnet 4.6, ~95K input tokens, ~2K output).
"""

import argparse
import json
import os
import sys
import urllib.request
from datetime import date

from _lib import list_client_slugs, load_config, load_extras, write_extras

FIREFLIES_KEY = os.environ.get("FIREFLIES_API_KEY")
ANTHROPIC_KEY = os.environ.get("ANTHROPIC_API_KEY")

EXTRACTION_PROMPT = """You are extracting weekly hub agenda content from a Fireflies-summarized sprint call between your team and {client_name}.

The input is Fireflies' AI summary — already filtered, structured, and free of cross-talk. Your job is to reformat it into the hub's expected shape, mapping each item to the correct Teamwork project.

Return JSON in EXACTLY this shape — nothing else, no markdown, no code fences:

{{
  "topics": [
    {{
      "title": "<short topic — what we'll cover at the next call>",
      "bullets": ["<3 prep bullets per topic>"],
      "project": "<exact match from the project list below>"
    }}
  ],
  "asks": [
    {{
      "title": "<what we need the client to do or decide>",
      "bullets": ["<2-3 specifics>"]
    }}
  ],
  "shipped": [
    "<one-line description of something your team completed this past week>"
  ],
  "biggestWin": "<one sentence — most impactful shipped item, who shipped it, the outcome>"
}}

Target: 4-6 topics, 1-3 asks, 4-7 shipped items. If the summary lacks clear info for a category, return an empty array — do not invent.

Active Teamwork projects (use these exact names in the "project" field):
{project_list}

Fireflies summary:
{summary_blob}
"""


def fireflies_query(query: str, body: dict) -> dict:
    req = urllib.request.Request(
        "https://api.fireflies.ai/graphql",
        data=json.dumps({"query": query, "variables": body}).encode(),
        headers={"Authorization": f"Bearer {FIREFLIES_KEY}", "Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.loads(r.read().decode())


def search_transcripts(query: str, limit: int = 3):
    """Search Fireflies for matching meetings (most recent first)."""
    gql = """
    query SearchTranscripts($keyword: String!, $limit: Int) {
      transcripts(keyword: $keyword, limit: $limit) {
        id title date
      }
    }
    """
    return (fireflies_query(gql, {"keyword": query, "limit": limit})
            .get("data", {}).get("transcripts", []))


def get_transcript_summary(transcript_id: str) -> dict:
    """Fetch ONLY Fireflies' pre-generated summary — much cheaper than raw sentences.

    Falls back to the bullet-point overview + keywords + action items per speaker.
    Avoids pulling the full sentence-by-sentence transcript (~95K chars per call).
    """
    gql = """
    query GetSummary($id: String!) {
      transcript(id: $id) {
        title
        date
        meeting_attendees { displayName email }
        summary {
          overview
          short_summary
          keywords
          action_items
          outline
          shorthand_bullet
          bullet_gist
        }
      }
    }
    """
    return fireflies_query(gql, {"id": transcript_id}).get("data", {}).get("transcript", {}) or {}


def format_summary_for_extraction(transcript_obj: dict) -> str:
    """Turn the Fireflies summary blob into a compact text input for Claude."""
    s = transcript_obj.get("summary", {}) or {}
    parts = []
    title = transcript_obj.get("title")
    if title:
        parts.append(f"# {title}")
    if s.get("short_summary"):
        parts.append(f"## Short summary\n{s['short_summary']}")
    if s.get("overview"):
        parts.append(f"## Overview (bullet points)\n{s['overview']}")
    if s.get("action_items"):
        parts.append(f"## Action items\n{s['action_items']}")
    if s.get("outline"):
        parts.append(f"## Outline\n{s['outline']}")
    if s.get("keywords"):
        kw = s["keywords"]
        if isinstance(kw, list):
            kw = ", ".join(kw)
        parts.append(f"## Keywords\n{kw}")
    if s.get("bullet_gist"):
        parts.append(f"## Gist\n{s['bullet_gist']}")
    attendees = transcript_obj.get("meeting_attendees") or []
    if attendees:
        names = ", ".join(a.get("displayName") or a.get("email", "") for a in attendees)
        parts.append(f"## Attendees\n{names}")
    return "\n\n".join(p for p in parts if p)


REQUIRED_KEYS = {"topics", "asks", "shipped", "biggestWin"}


def _strip_fences(content: str) -> str:
    """If Claude wrapped the JSON in code fences despite being told not to, strip them."""
    content = content.strip()
    if content.startswith("```"):
        content = content.split("\n", 1)[1].rsplit("```", 1)[0]
    return content.strip()


def _validate_extraction(parsed):
    """Validate the extracted JSON has the right shape. Returns an error
    string describing what's wrong (for the retry prompt), or None if valid."""
    if not isinstance(parsed, dict):
        return f"Expected a JSON object, got {type(parsed).__name__}"
    missing = REQUIRED_KEYS - parsed.keys()
    if missing:
        return f"Missing required key(s): {sorted(missing)}"
    for k in ("topics", "asks"):
        if not isinstance(parsed[k], list):
            return f"'{k}' must be a list, got {type(parsed[k]).__name__}"
        for i, item in enumerate(parsed[k]):
            if not isinstance(item, dict):
                return f"'{k}[{i}]' must be an object"
            if "title" not in item:
                return f"'{k}[{i}]' missing 'title'"
            if "bullets" in item and not isinstance(item["bullets"], list):
                return f"'{k}[{i}].bullets' must be a list"
    if not isinstance(parsed["shipped"], list):
        return "'shipped' must be a list"
    if not isinstance(parsed["biggestWin"], str):
        return "'biggestWin' must be a string"
    return None


def _claude_call(prompt: str) -> str:
    """Single Claude API call. Returns raw response text."""
    req = urllib.request.Request(
        "https://api.anthropic.com/v1/messages",
        data=json.dumps({
            "model": "claude-haiku-4-5-20251001",
            "max_tokens": 4096,
            "messages": [{"role": "user", "content": prompt}],
        }).encode(),
        headers={
            "x-api-key": ANTHROPIC_KEY,
            "anthropic-version": "2023-06-01",
            "content-type": "application/json",
        },
    )
    with urllib.request.urlopen(req, timeout=120) as r:
        resp = json.loads(r.read().decode())
    return resp["content"][0]["text"]


def claude_extract(client_name: str, project_names: list, summary_blob: str) -> dict:
    """Send the (small) Fireflies summary to Haiku for restructuring into hub shape.

    Validates response shape; retries once with corrective feedback if invalid.
    Haiku 4.5 is plenty for this — it's a structured-extraction task on
    already-curated text.
    """
    project_list = "\n".join(f"- {n}" for n in project_names)
    prompt = EXTRACTION_PROMPT.format(
        client_name=client_name, project_list=project_list, summary_blob=summary_blob)

    last_error = None
    for attempt in (1, 2):
        try:
            content = _strip_fences(_claude_call(prompt))
            parsed = json.loads(content)
        except json.JSONDecodeError as e:
            last_error = f"Response was not valid JSON: {e}. First 200 chars: {content[:200]!r}"
            print(f"  [refresh_weekly] attempt {attempt}: {last_error}")
            if attempt == 2:
                raise RuntimeError(f"Claude returned invalid JSON twice: {last_error}")
            prompt = (
                f"Your previous response was not valid JSON. {last_error}\n\n"
                f"Try again. Return ONLY a JSON object — no prose, no markdown, no code fences. "
                f"Same task as before:\n\n{prompt}"
            )
            continue

        err = _validate_extraction(parsed)
        if err is None:
            return parsed
        last_error = err
        print(f"  [refresh_weekly] attempt {attempt}: validation failed — {err}")
        if attempt == 2:
            raise RuntimeError(f"Claude returned invalid shape twice: {err}")
        prompt = (
            f"Your previous response had a structural problem: {err}\n\n"
            f"Fix it and return the corrected JSON object — same shape as the original prompt, "
            f"no markdown, no code fences. Original task:\n\n{prompt}"
        )

    raise RuntimeError(f"Claude extraction failed: {last_error}")


def refresh_weekly(slug: str, push: bool = False, dry_run: bool = False):
    if not FIREFLIES_KEY:
        sys.exit("ERROR: FIREFLIES_API_KEY not set")
    if not ANTHROPIC_KEY:
        sys.exit("ERROR: ANTHROPIC_API_KEY not set")
    cfg = load_config(slug)
    query = cfg.get("fireflies_meeting_search") or cfg["name"]
    print(f"[{slug}] searching Fireflies for {query!r}…")
    matches = search_transcripts(query, limit=3)
    if not matches:
        sys.exit(f"[{slug}] no transcripts matched {query!r}")
    latest = matches[0]
    print(f"[{slug}] latest: {latest['title']} ({date.fromtimestamp(latest['date'] / 1000).isoformat()})  id={latest['id']}")
    print(f"[{slug}] fetching Fireflies summary (not raw transcript)…")
    transcript_obj = get_transcript_summary(latest["id"])
    summary_blob = format_summary_for_extraction(transcript_obj)
    print(f"[{slug}] summary blob: {len(summary_blob):,} chars (vs ~95K for raw)")
    project_names = [name for _, name in cfg["teamwork_projects"]]
    print(f"[{slug}] sending to Claude Haiku 4.5 for extraction…")
    extracted = claude_extract(cfg["name"], project_names, summary_blob)
    print(f"[{slug}] extracted: {len(extracted.get('topics', []))} topics, {len(extracted.get('asks', []))} asks, {len(extracted.get('shipped', []))} shipped")
    if dry_run:
        print(json.dumps(extracted, indent=2))
        return
    extras = load_extras(slug)
    extras["weeklyTopics"] = extracted.get("topics", [])
    extras["weeklyAsks"] = extracted.get("asks", [])
    extras["weeklyShipped"] = extracted.get("shipped", [])
    extras["weeklyBiggestWin"] = extracted.get("biggestWin", "")
    if extras.get("weeklyMeeting"):
        extras["weeklyMeeting"]["lastMeetingDate"] = date.fromtimestamp(latest["date"] / 1000).isoformat()
        extras["weeklyMeeting"]["lastMeetingSource"] = f"Fireflies transcript {latest['id']}"
    write_extras(slug, extras)
    print(f"[{slug}] extras updated")
    # Now run the full refresh (rebuild + optional push)
    from refresh_data import refresh_one
    refresh_one(slug, push=push)


def main():
    ap = argparse.ArgumentParser(description="Refresh weekly page from latest sprint-call transcript")
    ap.add_argument("slug", help="Client slug (e.g. example-client)")
    ap.add_argument("--push", action="store_true", help="Commit + push after rebuild")
    ap.add_argument("--dry-run", action="store_true", help="Just print extracted JSON, don't write")
    args = ap.parse_args()
    if args.slug not in list_client_slugs():
        sys.exit(f"Unknown slug {args.slug!r}. Available: {list_client_slugs()}")
    refresh_weekly(args.slug, push=args.push, dry_run=args.dry_run)


if __name__ == "__main__":
    main()
