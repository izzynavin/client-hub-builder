#!/usr/bin/env python3
"""Build per-client hub folder from the DemoClient template + transformed data.

Usage:
  python3 build_hub.py [<slug>]

Reads:
  - assets/_template/         DemoClient source
  - clients/{slug}/config.json
  - clients/{slug}/assets/    per-client assets (logos)
  - .cache/{slug}.js          transformed data (run transform.py first)

Writes to $CLIENT_HUBS_OUTPUT/{slug}/ (default: ~/GitHub/Izzy Repo/leanscale-hub/{slug}/)

Preserves .git, .github, .netlify in the output folder across rebuilds.
"""

import os
import re
import shutil
import sys
from pathlib import Path

from _lib import (
    list_client_slugs, load_config, cache_path,
    output_dir, assets_dir, TEMPLATE_DIR, load_patcher,
)


def inject_before_body(path, script_html):
    """Splice a script block in before </body> on the given HTML file."""
    if not path.exists():
        return
    with open(path) as f:
        content = f.read()
    with open(path, "w") as f:
        f.write(content.replace("</body>", script_html + "\n</body>"))

# Files / dirs to skip when copying the template
SKIP = {".git", ".netlify", "netlify", "node_modules", "index-standalone.html",
        "meridian-logo.svg", "meridian-logo-white.svg"}
# State preserved in the output folder across rebuilds (never deleted)
PRESERVE = {".git", ".github", ".netlify"}


def copy_template(slug):
    out = output_dir(slug)
    if out.exists():
        for entry in os.listdir(out):
            if entry in PRESERVE:
                continue
            target = out / entry
            if target.is_dir():
                shutil.rmtree(target)
            else:
                target.unlink()
    else:
        out.mkdir(parents=True)
    for entry in os.listdir(TEMPLATE_DIR):
        if entry in SKIP:
            continue
        src = TEMPLATE_DIR / entry
        dst = out / entry
        if src.is_dir():
            shutil.copytree(src, dst, ignore=shutil.ignore_patterns(*SKIP))
        else:
            shutil.copy2(src, dst)
    return out


def patch_file(path, replacements):
    with open(path) as f:
        content = f.read()
    for old, new in replacements:
        if isinstance(old, re.Pattern):
            content = old.sub(new, content)
        else:
            content = content.replace(old, new)
    with open(path, "w") as f:
        f.write(content)


def build(slug):
    cfg = load_config(slug)
    name = cfg["name"]
    out = copy_template(slug)
    print(f"[{slug}] copied template to {out}")

    # Per-client assets (logos)
    asrc = assets_dir(slug)
    if asrc.is_dir():
        for fn in os.listdir(asrc):
            shutil.copy2(asrc / fn, out / "shared" / fn)
        print(f"[{slug}] copied {len(list(asrc.iterdir()))} per-client asset(s)")

    # Remove orphaned DemoClient scaffold pages
    if cfg.get("qbr_url"):
        orphan_qbr = out / "pages" / "qbr.html"
        if orphan_qbr.exists():
            orphan_qbr.unlink()
    apps_dir = out / "apps"
    if apps_dir.is_dir():
        for fn in os.listdir(apps_dir):
            if fn.endswith(".html"):
                (apps_dir / fn).unlink()

    # Drop in data file
    src_data = cache_path(slug, "js")
    dst_data = out / "data" / f"{slug}.js"
    shutil.copy(src_data, dst_data)
    old_meridian = out / "data" / "meridian.js"
    if old_meridian.exists():
        old_meridian.unlink()
    print(f"[{slug}] wrote data/{slug}.js")

    # HTML replacements
    html_replacements = [
        ("./data/meridian.js", f"./data/{slug}.js"),
        ("../data/meridian.js", f"../data/{slug}.js"),
        ("window.MERIDIAN", "window.HUB_DATA"),
        ("MERIDIAN.", "HUB_DATA."),
        ("meridianTeam", "clientTeam"),
        ("· DemoClient", f"· {name}"),
        ("DemoClient engagement", f"{name} engagement"),
        ("DemoClient project", f"{name} project"),
        ("the DemoClient team", f"the {name} team"),
        ("meridian-logo-white.svg", "leanscale-logo-white.png"),
        ("meridian-logo.svg", "leanscale-mark.png"),
        ("Welcome back to your <span class=\"accent\">Client Hub,</span> Morgan!",
         f"Welcome back to your <span class=\"accent\">Client Hub,</span> {cfg['greeting_name']}!"),
        ("title=\"Morgan Ellis · VP Revenue Ops, DemoClient\"", f"title=\"{cfg['topbar_title']}\""),
        (">ME</div>", f">{cfg['topbar_initials']}</div>"),
        ("DemoClient", name),
        ("Morgan Ellis", "your team"),
        ("Priya Raman", "your team"),
        (re.compile(r"\bMorgan\b"), "the team"),
        (re.compile(r"\bPriya\b"), "the team"),
    ]
    for root, _, files in os.walk(out):
        for f in files:
            if f.endswith((".html", ".js")) and f != f"{slug}.js":
                patch_file(os.path.join(root, f), html_replacements)

    # Topbar: client logo or text label
    topbar_path = out / "shared" / "topbar.html"
    with open(topbar_path) as f:
        topbar = f.read()
    logo_white = cfg.get("logo_white")
    if logo_white:
        client_logo = (
            f'<span class="client-logo">'
            f'<img src="./{logo_white}" alt="{name}" style="height: 22px; display: block;" />'
            f'</span>'
        )
    else:
        client_logo = f'<span class="client-name-label">{name}</span>'
    topbar = re.sub(r'<span class="client-logo">.*?</span>', client_logo, topbar, flags=re.DOTALL)
    if cfg.get("qbr_url"):
        topbar = topbar.replace(
            '<a href="./pages/qbr.html" data-nav="qbr">QBR</a>',
            f'<a href="{cfg["qbr_url"]}" target="_blank" rel="noopener" data-nav="qbr">QBR ↗</a>',
        )
    with open(topbar_path, "w") as f:
        f.write(topbar)

    # Hours page patcher (counters + engagement-start eyebrow)
    _patch_hours(out)
    # Hours-by-category pie chart with toggle
    _patch_hours_chart(out)
    # Projects page patcher (counters + recency sort + remove Key milestones)
    _patch_projects(out)
    # Index home patcher (apps section visibility + counters)
    _patch_index(out, cfg)
    # Weekly page patcher (meeting card + topics + asks + recap from extras)
    _patch_weekly(out)
    # Requests page patcher (project dropdown from HUB_DATA.projects)
    _patch_requests(out)
    # Footer slack channel + apps empty state CSS + tab-bar-sm CSS
    _append_css(out)
    _patch_footers_and_slack(out, cfg)

    print(f"[{slug}] DONE")
    return out


# -------- per-page patchers --------

def _patch_hours(out):
    inject_before_body(out / "pages" / "hours.html", load_patcher("hours"))


def _patch_hours_chart(out):
    p = out / "pages" / "hours.html"
    if not p.exists(): return
    with open(p) as f: hh = f.read()
    hh = hh.replace(
        '<div class="eyebrow">Distribution</div>\n            <h3>Hours by category</h3>',
        '<div class="eyebrow">Distribution</div>\n            <h3>Hours by category</h3>\n            <div class="tab-bar tab-bar-sm" id="catTabs" style="margin-top:8px;">\n              <button data-cat="month" class="active">This month</button>\n              <button data-cat="quarter">This quarter</button>\n              <button data-cat="ytd">Year to date</button>\n            </div>',
    )
    old = """// Category doughnut
const ctx2 = document.getElementById('categoryChart').getContext('2d');
new Chart(ctx2, {
  type: 'doughnut',
  data: {
    labels: m.hoursByCategory.map(x => x.category),
    datasets: [{
      data: m.hoursByCategory.map(x => x.hours),
      backgroundColor: m.hoursByCategory.map(x => x.color),
      borderWidth: 2, borderColor: '#fff',
    }],
  },
  options: {
    responsive: true, maintainAspectRatio: false,
    cutout: '65%',
    plugins: { legend: { display: false } },
  },
});
const legend = document.getElementById('categoryLegend');
m.hoursByCategory.forEach(c => {
  legend.insertAdjacentHTML('beforeend', `
    <div class="flex-between" style="padding: 6px 0; font-size:13px;">
      <div class="flex-center gap-sm"><span style="width:10px; height:10px; border-radius:2px; background:${c.color};"></span><span>${c.category}</span></div>
      <span class="num text-muted">${c.hours} hrs</span>
    </div>
  `);
});"""
    new = """// Pie chart with Month / Quarter / YTD toggle
const ctx2 = document.getElementById('categoryChart').getContext('2d');
const cat = m.hoursByCategory || {};
const catData = Array.isArray(cat) ? { month: cat, quarter: cat, ytd: cat } : cat;
let categoryChart = null;
function renderCategoryChart(window) {
  const items = (catData[window] || []);
  if (categoryChart) categoryChart.destroy();
  categoryChart = new Chart(ctx2, {
    type: 'pie',
    data: { labels: items.map(x => x.category),
            datasets: [{ data: items.map(x => x.hours), backgroundColor: items.map(x => x.color), borderWidth: 2, borderColor: '#fff' }] },
    options: { responsive: true, maintainAspectRatio: false, plugins: { legend: { display: false } } },
  });
  const legend = document.getElementById('categoryLegend');
  legend.innerHTML = '';
  const total = items.reduce((s, c) => s + (c.hours || 0), 0);
  items.forEach(c => {
    const pctVal = total > 0 ? Math.round(100 * c.hours / total) : 0;
    legend.insertAdjacentHTML('beforeend', `
      <div class="flex-between" style="padding: 6px 0; font-size:13px;">
        <div class="flex-center gap-sm"><span style="width:10px; height:10px; border-radius:2px; background:${c.color};"></span><span>${c.category}</span></div>
        <span class="num text-muted">${c.hours} hrs · ${pctVal}%</span>
      </div>
    `);
  });
  if (items.length === 0) {
    legend.insertAdjacentHTML('beforeend', '<div class="text-muted" style="padding:12px 0; font-size:13px;">No hours logged in this window yet.</div>');
  }
}
renderCategoryChart('month');
document.querySelectorAll('#catTabs button').forEach(btn => {
  btn.addEventListener('click', () => {
    document.querySelectorAll('#catTabs button').forEach(b => b.classList.remove('active'));
    btn.classList.add('active');
    renderCategoryChart(btn.dataset.cat);
  });
});"""
    hh = hh.replace(old, new)
    with open(p, "w") as f: f.write(hh)


def _patch_projects(out):
    p = out / "pages" / "projects.html"
    if not p.exists(): return
    with open(p) as f: ph = f.read()
    # Replace progress-based sort with recency sort
    old_sort = """// Sort: Active first (by progress desc), then Complete
const entries = Object.values(grouped).sort((a, b) => {
  if (a.project.status === 'complete' && b.project.status !== 'complete') return 1;
  if (a.project.status !== 'complete' && b.project.status === 'complete') return -1;
  return (b.project.progress || 0) - (a.project.progress || 0);
});"""
    new_sort = """// Sort: Active first, Complete last; PM project always last;
// otherwise most-recently-worked-on first.
const entries = Object.values(grouped).sort((a, b) => {
  const pa = a.project, pb = b.project;
  if (pa.status === 'complete' && pb.status !== 'complete') return 1;
  if (pa.status !== 'complete' && pb.status === 'complete') return -1;
  if (pa.isPM && !pb.isPM) return 1;
  if (!pa.isPM && pb.isPM) return -1;
  return (pb.lastWorkedOn || '').localeCompare(pa.lastWorkedOn || '');
});"""
    ph = ph.replace(old_sort, new_sort)
    # Strip "Key milestones" section
    ph = ph.replace(
        "${milestonesHtml ? `\n              <div style=\"margin-top: 18px;\">\n                <div class=\"eyebrow\" style=\"margin-bottom:6px;\">Key milestones</div>\n                <ul class=\"project-milestones\">${milestonesHtml}</ul>\n              </div>\n            ` : ''}\n\n            ",
        "",
    )
    # Stats patcher (loaded from assets/patchers/projects.js)
    ph = ph.replace("</body>", load_patcher("projects") + "\n</body>")
    with open(p, "w") as f: f.write(ph)


def _patch_index(out, cfg):
    inject_before_body(out / "index.html", load_patcher("index"))



def _patch_weekly(out):
    """Strip DemoClient-specific JS leftovers in weekly.html, then inject our patcher."""
    p = out / "pages" / "weekly.html"
    if not p.exists(): return
    with open(p) as f: html = f.read()
    # Replace hardcoded topics array with extras-driven empty default
    html = re.sub(
        r"// Topics — high-level topic \+ prep bullets underneath\nconst topics = \[.*?\];",
        "// Topics — populate via extras/{slug}.json (HUB_DATA.weeklyTopics) when ready.\nconst topics = (window.HUB_DATA && window.HUB_DATA.weeklyTopics) || [];",
        html, flags=re.DOTALL,
    )
    # Show ALL clientTeam (Required first, Optional after)
    html = html.replace(
        "m.clientTeam.filter(p => p.type === 'Executive Sponsor' || p.type === 'Primary Contact').forEach",
        "(m.clientTeam || []).slice().sort((a, b) => (a.type === 'Optional') - (b.type === 'Optional')).forEach",
    )
    html = html.replace("'Priority vs. Lead Scoring v2 and GTM Lifecycle',\n", "")
    # Inject the weekly patcher (renders meeting card + topics/asks/recap from extras)
    html = html.replace("</body>", load_patcher("weekly") + "\n</body>")
    with open(p, "w") as f: f.write(html)



def _patch_requests(out):
    """Replace DemoClient's hardcoded project dropdown with one hydrated from HUB_DATA."""
    p = out / "pages" / "requests.html"
    if not p.exists(): return
    with open(p) as f: rh = f.read()
    rh = rh.replace(
        '<select class="form-select">\n              <option>— Select a project —</option>\n              <option>Lead Scoring v2 Rebuild</option>\n              <option>GTM Lifecycle Mapping</option>\n              <option>Pipeline Review Automation</option>\n              <option>CRM Data Hygiene Sprint</option>\n              <option>Other / not project-specific</option>\n            </select>',
        '<select class="form-select" id="projectSelect">\n              <option>— Select a project —</option>\n              <option>Other / not project-specific</option>\n            </select>',
    )
    rh = rh.replace("</body>", load_patcher("requests") + "\n</body>")
    with open(p, "w") as f: f.write(rh)



def _append_css(out):
    css_path = out / "shared" / "hub.css"
    with open(css_path, "a") as f:
        f.write("""
/* per-client name label in topbar (replaces SVG client-logo) */
.client-name-label {
  font-family: var(--font-display, "DM Serif Text", serif);
  font-size: 18px; letter-spacing: -0.01em;
  color: var(--ls-off-white, #fffbff); white-space: nowrap;
}
.tab-bar.tab-bar-sm button { padding: 4px 10px; font-size: 11px; letter-spacing: 0.04em; }
.apps-empty {
  border: 1px dashed rgba(0,0,0,0.18); border-radius: var(--radius);
  padding: 56px 32px; text-align: center; background: rgba(255,255,255,0.5);
}
.apps-empty .icon { font-size: 32px; margin-bottom: 12px; opacity: 0.5; }
.apps-empty h3 { font-family: var(--font-display, serif); font-size: 22px; margin-bottom: 8px; color: var(--ls-eggplant); }
.apps-empty p { color: var(--ls-muted, #595959); max-width: 520px; margin: 0 auto; line-height: 1.55; }
""")


def _patch_footers_and_slack(out, cfg):
    slack = cfg.get("slack_channel")
    if not slack:
        return
    slack_url = f"https://leanscale.slack.com/archives/{slack.lstrip('#')}"
    slack_anchor = f'<a href="{slack_url}" target="_blank" rel="noopener">{slack}</a>'
    mail_anchor = '<a href="mailto:you@yourcompany.com">you@yourcompany.com</a>'

    for root, _, files in os.walk(out):
        for fn in files:
            if not fn.endswith(".html"):
                continue
            fp = os.path.join(root, fn)
            with open(fp) as f: c = f.read()
            if "#ls-meridian" in c:
                c = c.replace("#ls-meridian", slack)
            if f"Questions? {mail_anchor}" in c:
                c = c.replace(f"Questions? {mail_anchor}", f"{slack_anchor} · {mail_anchor}")
            if "footer-inner" in c:
                footer_section = c.split("footer-inner", 1)[1].split("</footer>", 1)[0]
                if slack_anchor not in footer_section:
                    c = c.replace(f"· {mail_anchor}", f"· {slack_anchor} · {mail_anchor}")
            with open(fp, "w") as f: f.write(c)

    # Apps page empty state
    apps_path = out / "pages" / "apps.html"
    if apps_path.exists():
        with open(apps_path) as f: ah = f.read()
        ah = ah.replace(
            '<div class="flex gap-sm mb-32">\n      <button class="btn btn-sm" style="background:var(--accent); color:#fff; border-color:var(--accent);">All (8)</button>\n      <button class="btn btn-sm">Live</button>\n      <button class="btn btn-sm">In Progress</button>\n      <button class="btn btn-sm">Coming Soon</button>\n    </div>\n\n    <div id="apps-grid" class="grid-3"></div>',
            '<div id="apps-filters" class="flex gap-sm mb-32" style="display:none;"></div>\n\n    <div id="apps-grid" class="grid-3"></div>\n    <div id="apps-empty" class="apps-empty" style="display:none;">\n      <div class="icon"><i data-lucide="package-open"></i></div>\n      <h3>No apps yet</h3>\n      <p>As we ship deliverables for ' + cfg["name"] + ' — dashboards, lead-scoring models, automation scripts — they\'ll show up here. <a href="./requests.html">Request something specific</a> if there\'s a workflow you want us to tackle next.</p>\n    </div>',
        )
        ah = ah.replace(
            'const grid = document.getElementById(\'apps-grid\');\nm.apps.forEach',
            'const grid = document.getElementById(\'apps-grid\');\nconst emptyState = document.getElementById(\'apps-empty\');\nconst filters = document.getElementById(\'apps-filters\');\nif (!m.apps || m.apps.length === 0) {\n  if (emptyState) emptyState.style.display = \'block\';\n} else {\n  if (filters) filters.style.display = \'\';\n}\n(m.apps || []).forEach',
        )
        with open(apps_path, "w") as f: f.write(ah)


if __name__ == "__main__":
    only = sys.argv[1] if len(sys.argv) > 1 else None
    slugs = [only] if only else list_client_slugs()
    for slug in slugs:
        build(slug)
