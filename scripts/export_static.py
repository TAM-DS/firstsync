"""Export the portal as a static walkthrough for GitHub Pages.

Runs the real portal (same engines, same templates) against the synthetic orgs in a
throwaway state directory, saves each step as an HTML page, and rewrites links and
form buttons so the pages work without a server:

    index.html
    org/<org>/index.html      connect: what the connected user can read
    org/<org>/mapped.html     after loading Claude's saved proposals
    org/<org>/mappings.html   Claude's saved proposals, as reviewed by the admin
    org/<org>/dryrun.html     the deterministic preview
    org/<org>/approved.html   after the demo admin approves (hash-bound)
    org/<org>/migrated.html   after the migration
    org/<org>/report.html     go-live report

Nothing here calls a model or a live org. Proposals are the saved evaluation output in
results/, exactly as the hosted portal loads them. The approval and migration in the
walkthrough are the demo admin's clicks, replayed once in a temporary directory that is
deleted afterwards; they write only to that scratch SQLite target.

    pip install -e ".[portal]"
    python scripts/export_static.py --out site
"""

from __future__ import annotations

import argparse
import os
import re
import shutil
import tempfile
from pathlib import Path

BANNER = (
    '<p class="banner" style="margin:0 0 18px">Static walkthrough. Every page was produced by '
    "the real FirstSync engines on synthetic orgs, with Claude's saved proposals. Buttons "
    "move between recorded steps; nothing is sent anywhere. "
    '<a href="https://github.com/TAM-DS/firstsync">Run it yourself</a>.</p>'
)


def _rel(depth: int) -> str:
    return "../" * depth


def _rewrite(html: str, depth: int, org: str | None, home: str = "index.html") -> str:
    up = _rel(depth)
    # Forms become links to the recorded next step.
    form_targets = {
        "seed": "mapped.html",
        "approve": "approved.html",
        "migrate": "report.html",
        "reset": "index.html",
    }

    def form(m: re.Match[str]) -> str:
        action, label = m.group(1), m.group(2)
        verb = action.rsplit("/", 1)[-1]
        if verb == "sync" or verb not in form_targets:
            return ""
        conn = action.split("/")[2]
        here = org == conn
        href = form_targets[verb] if here else f"{up}org/{conn}/{form_targets[verb]}"
        cls = "btn secondary" if verb in ("reset",) else "btn"
        if verb == "migrate" and "Re-run" in label:
            return ""
        return f'<a class="{cls}" href="{href}">{label}</a>'

    html = re.sub(
        r'<form method="post" action="([^"]+)"[^>]*>\s*<button[^>]*>(.*?)</button>\s*</form>',
        form,
        html,
        flags=re.S,
    )

    def link(m: re.Match[str]) -> str:
        path = m.group(1)
        if path == "/":
            return f'href="{up}index.html"'
        parts = path.strip("/").split("/")
        if parts[0] == "org" and len(parts) == 2:
            target = f"org/{parts[1]}/{home if parts[1] == org else 'index.html'}"
        elif parts[0] == "org" and len(parts) == 3:
            target = f"org/{parts[1]}/{parts[2]}.html"
        else:
            return m.group(0)
        return f'href="{up}{target}"'

    return re.sub(r'href="(/[^"]*)"', link, html)


def _insert_banner(html: str) -> str:
    return html.replace('<main><div class="wrap">', '<main><div class="wrap">' + BANNER, 1)


def export(out: Path, orgs: list[str] | None = None) -> list[str]:
    state = Path(tempfile.mkdtemp(prefix="firstsync-static-"))
    os.environ["FIRSTSYNC_STATE_DIR"] = str(state)
    os.environ["FIRSTSYNC_AUDIT_LOG"] = str(state / "audit.jsonl")
    from fastapi.testclient import TestClient

    from firstsync.config import get_settings

    if hasattr(get_settings, "cache_clear"):
        get_settings.cache_clear()
    from firstsync.connections import available_fixtures
    from firstsync.portal import seed
    from firstsync.portal.app import app

    client = TestClient(app)
    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True)
    written: list[str] = []

    def save(rel: str, html: str, depth: int, org: str | None, home: str = "index.html") -> None:
        page = _insert_banner(_rewrite(html, depth, org, home))
        path = out / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(page, encoding="utf-8")
        written.append(rel)

    try:
        names = orgs or [c for c in available_fixtures() if seed.has_demo(c)]
        index = client.get("/").text
        # Only list orgs we export.
        save("index.html", index, 0, None)
        for org in names:

            def page(path: str, rel: str, home: str = "index.html", org: str = org) -> None:
                save(f"org/{org}/{rel}", client.get(path).text, 2, org, home)

            page(f"/org/{org}", "index.html")
            client.post(f"/org/{org}/seed", follow_redirects=False)
            page(f"/org/{org}", "mapped.html", "mapped.html")
            page(f"/org/{org}/mappings", "mappings.html", "mapped.html")
            page(f"/org/{org}/dryrun", "dryrun.html", "mapped.html")
            client.post(f"/org/{org}/approve", follow_redirects=False)
            page(f"/org/{org}", "approved.html", "approved.html")
            client.post(f"/org/{org}/migrate", follow_redirects=False)
            page(f"/org/{org}", "migrated.html", "migrated.html")
            page(f"/org/{org}/report", "report.html", "migrated.html")
    finally:
        shutil.rmtree(state, ignore_errors=True)
    (out / ".nojekyll").write_text("")
    return written


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--out", type=Path, default=Path("site"))
    ap.add_argument(
        "--org", action="append", help="limit to these orgs (default: every org with proposals)"
    )
    args = ap.parse_args()
    pages = export(args.out, args.org)
    print(f"wrote {len(pages)} pages to {args.out}/")


if __name__ == "__main__":
    main()
