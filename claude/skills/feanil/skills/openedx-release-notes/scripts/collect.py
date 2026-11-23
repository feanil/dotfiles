#!/usr/bin/env python3
# /// script
# requires-python = ">=3.11"
# ///
"""collect.py - gather release-note candidates since the last Open edX release.

    uv run collect.py                           # window: last release cut -> now
    uv run collect.py --since 2026-04-30        # explicit window start (date or ISO datetime)
    uv run collect.py --repo openedx/edx-ora2   # extra repos; openedx/openedx-platform is always in
    uv run collect.py --release willow          # upcoming release (default: read from the docs index)
    uv run collect.py --json out.json           # also save everything collected
    uv run collect.py --no-coverage             # skip the "already in the notes / wiki" check

The window starts at the merge-base of master and the newest release/<name>
branch on openedx-platform. That is the fork point, before any backport or
security cherry-pick landed on the branch, so the branch tip or a release tag
would be wrong.

Sources, all public:
  - the DEPR board (openedx org project 9): tickets in Transition Unblocked,
    Breaking Changes Unblocked or Plan Completed, with the PRs that mention
    them (issue timeline cross-references)
  - merged PRs in the window on each repo, flagged by signal: mentions a DEPR,
    conventional-commit breaking marker, touches settings/toggle files or
    migrations, removal words in the title, docs changes
  - the upcoming release's dev/op and feature notes on docs.openedx.org and
    its "<Release> - Operator/Dev Notes" wiki page, to mark what is covered

Reads GitHub (gh must be logged in with project read scope), docs.openedx.org
and the public wiki. Writes only the --json file. Prints a markdown report.
"""
from __future__ import annotations

import argparse
import base64
import datetime as dt
import html
import json
import re
import subprocess
import sys
import urllib.parse
import urllib.request
from collections import Counter

PLATFORM = "openedx/openedx-platform"
DOCS_REPO = "openedx/docs.openedx.org"
BOARD = 9
BOARD_OWNER = "openedx"
WIKI = "https://openedx.atlassian.net/wiki/rest/api/content"
ACTIVE_STATUSES = ("Transition Unblocked", "Breaking Changes Unblocked", "Plan Completed")

SETTINGS_FILES = re.compile(r"(^|/)envs/(common|production|devstack|test)\.py$|(^|/)settings(/|\.py$)")
MIGRATIONS = re.compile(r"/migrations/\d+")
DOCS_FILES = re.compile(r"^docs/|\.rst$")
BREAKING_TITLE = re.compile(r"^\s*[a-z]+(\([^)]*\))?!:")
REMOVAL_TITLE = re.compile(r"\b(remove|removes|removed|removing|drop|drops|dropped|delete|deletes|deprecat\w*|retire\w*)\b", re.I)
DEPR_REF = re.compile(r"\[DEPR\]|\bDEPR\b|public-engineering/issues/\d+", re.I)
TOGGLE_WORDS = re.compile(r"\b(waffle|toggle|feature flag|FEATURES\[|settings?\b)", re.I)
CAPS_NAME = re.compile(r"\b[A-Z][A-Z0-9_]{5,}\b")


def log(msg: str) -> None:
    print(msg, file=sys.stderr, flush=True)


def gh(*args: str, parse: bool = True):
    out = subprocess.run(["gh", *args], check=True, capture_output=True, text=True).stdout
    return json.loads(out) if parse else out


def gh_api(path: str, params: dict | None = None, paginate: bool = False):
    if params:  # query string, not -f: -f would turn the request into a POST
        path += ("&" if "?" in path else "?") + urllib.parse.urlencode(params)
    args = ["api", path]
    if paginate:
        args += ["--paginate", "--slurp"]
    data = gh(*args)
    if paginate:
        flat = []
        for page in data:
            flat.extend(page if isinstance(page, list) else [page])
        return flat
    return data


def graphql(query: str, **variables):
    args = ["api", "graphql", "-f", f"query={query}"]
    for k, v in variables.items():
        args += ["-F" if isinstance(v, int) else "-f", f"{k}={v}"]
    return gh(*args)


def parse_when(s: str) -> dt.datetime:
    s = s.replace("Z", "+00:00")
    if len(s) == 10:
        s += "T00:00:00+00:00"
    return dt.datetime.fromisoformat(s)


# ---------------------------------------------------------------- window ----

def find_cut(repo: str = PLATFORM) -> dict:
    refs = gh_api(f"repos/{repo}/git/matching-refs/heads/release/")
    names = [r["ref"].removeprefix("refs/heads/release/") for r in refs]
    names = [n for n in names if "/" not in n and "." not in n]
    if not names:
        sys.exit(f"no release/<name> branches on {repo}")
    name = max(names)  # Open edX release names are alphabetical, so max is newest
    cmp = gh_api(f"repos/{repo}/compare/master...release/{name}")
    mb = cmp["merge_base_commit"]
    return {
        "release": name,
        "branch": f"release/{name}",
        "sha": mb["sha"],
        "when": mb["commit"]["committer"]["date"],
        "subject": mb["commit"]["message"].split("\n", 1)[0],
    }


def next_release_from_docs() -> str | None:
    try:
        raw = gh_api(f"repos/{DOCS_REPO}/contents/source/community/release_notes/index.rst")
    except subprocess.CalledProcessError:
        return None
    text = base64.b64decode(raw["content"]).decode()
    lines = [l.strip() for l in text.splitlines()]
    for i, line in enumerate(lines):
        if "The Current Release" in line:
            for later in lines[i + 1:]:
                m = re.search(r"<([a-z]+)>\s*$", later)
                if m:
                    return m.group(1)
    return None


# ----------------------------------------------------------------- board ----

def parse_form(body: str) -> dict[str, str]:
    fields: dict[str, str] = {}
    current = None
    for line in (body or "").splitlines():
        if line.startswith("### "):
            current = line[4:].strip()
            fields[current] = ""
        elif current:
            fields[current] += line + "\n"
    return {k: v.strip() for k, v in fields.items()}


def issue_prs(repo: str, number: int) -> list[dict]:
    events = gh_api(f"repos/{repo}/issues/{number}/timeline", {"per_page": "100"}, paginate=True)
    seen: dict[str, dict] = {}
    for ev in events:
        if ev.get("event") != "cross-referenced":
            continue
        src = (ev.get("source") or {}).get("issue") or {}
        pr = src.get("pull_request")
        if not pr:
            continue
        url = src["html_url"]
        seen[url] = {
            "url": url,
            "repo": "/".join(url.split("/")[3:5]),
            "number": src["number"],
            "title": src["title"],
            "merged_at": pr.get("merged_at"),
            "state": src["state"],
        }
    return list(seen.values())


def board_tickets(since: dt.datetime) -> list[dict]:
    data = gh("project", "item-list", str(BOARD), "--owner", BOARD_OWNER, "--limit", "500", "--format", "json")
    out = []
    items = [i for i in data["items"] if i.get("status") in ACTIVE_STATUSES and "content" in i]
    log(f"board: {len(items)} tickets in {', '.join(ACTIVE_STATUSES)}")
    for i in items:
        c = i["content"]
        repo, number = c["repository"], c["number"]
        issue = gh_api(f"repos/{repo}/issues/{number}")
        prs = issue_prs(repo, number)
        closed = issue.get("closed_at")
        prs_in_window = [p for p in prs if p["merged_at"] and parse_when(p["merged_at"]) >= since]
        closed_in_window = bool(closed and parse_when(closed) >= since)
        if not (closed_in_window or prs_in_window or i["status"] != "Plan Completed"):
            continue
        fields = parse_form(issue.get("body") or "")
        out.append({
            "repo": repo,
            "number": number,
            "url": issue["html_url"],
            "title": c["title"],
            "status": i["status"],
            "closed_at": closed,
            "closed_in_window": closed_in_window,
            "last_release_with_feature": i.get("last Release with Feature"),
            "earliest_release": fields.get("Earliest Open edX Named Release with Breaking Changes", ""),
            # standard form: Removal / Replacement; fast-track form: Description / Task List
            "removal": (fields.get("Removal") or fields.get("Description") or "")[:1500],
            "replacement": (fields.get("Replacement") or fields.get("Task List") or "")[:1500],
            "prs": prs,
            "prs_in_window": prs_in_window,
        })
    return out


# ------------------------------------------------------------------- PRs ----

PR_QUERY = """
query($q: String!, $after: String) {
  search(type: ISSUE, query: $q, first: 50, after: $after) {
    issueCount
    pageInfo { hasNextPage endCursor }
    nodes { ... on PullRequest {
      number title url bodyText mergedAt
      author { login }
      labels(first: 20) { nodes { name } }
      files(first: 100) { totalCount nodes { path } }
    } }
  }
}
"""


def merged_prs(repo: str, since: dt.datetime) -> list[dict]:
    # base: the default branch only. Backports and security fixes merged into
    # release/<name> branches are not new in the next release.
    base = gh_api(f"repos/{repo}")["default_branch"]
    q = f"repo:{repo} is:pr is:merged base:{base} merged:>={since.strftime('%Y-%m-%dT%H:%M:%SZ')}"
    after, prs = None, []
    while True:
        data = graphql(PR_QUERY, q=q, **({"after": after} if after else {}))["data"]["search"]
        for n in data["nodes"]:
            if n:
                prs.append(n)
        if not data["pageInfo"]["hasNextPage"]:
            break
        after = data["pageInfo"]["endCursor"]
    log(f"{repo}: {len(prs)} merged PRs since {since.date()}")
    return prs


def signals(pr: dict) -> list[str]:
    title, body = pr["title"], pr.get("bodyText") or ""
    paths = [f["path"] for f in pr["files"]["nodes"]]
    labels = [l["name"] for l in pr["labels"]["nodes"]]
    s = []
    if DEPR_REF.search(title) or DEPR_REF.search(body) or any("depr" in l.lower() for l in labels):
        s.append("depr")
    if BREAKING_TITLE.match(title) or "BREAKING CHANGE" in body:
        s.append("breaking")
    if any(SETTINGS_FILES.search(p) for p in paths):
        s.append("settings")
    elif TOGGLE_WORDS.search(title):
        s.append("toggle-words")
    if any(MIGRATIONS.search(p) for p in paths):
        s.append("migration")
    if REMOVAL_TITLE.search(title):
        s.append("removal-words")
    if any(l.lower() in ("release notes", "needs release notes", "breaking change") for l in labels):
        s.append("label")
    # docs-touched is an annotation, never the only reason to flag a PR
    if s and any(DOCS_FILES.search(p) for p in paths):
        s.append("docs-touched")
    return s


# -------------------------------------------------------------- coverage ----

def docs_text(release: str) -> str:
    text = ""
    for page in ("dev_op_release_notes.rst", "feature_release_notes.rst"):
        try:
            raw = gh_api(f"repos/{DOCS_REPO}/contents/source/community/release_notes/{release}/{page}")
            text += base64.b64decode(raw["content"]).decode() + "\n"
        except subprocess.CalledProcessError:
            log(f"docs: no {release}/{page} yet")
    return text


def wiki_text(release: str) -> tuple[str, str]:
    title = f"{release.capitalize()} - Operator/Dev Notes"
    cql = urllib.parse.quote(f'title="{title}" and type=page')
    try:
        with urllib.request.urlopen(f"{WIKI}/search?cql={cql}&limit=5", timeout=30) as r:
            results = json.load(r).get("results", [])
        if not results:
            log(f"wiki: no page titled {title!r}")
            return "", ""
        pid = results[0]["id"]
        with urllib.request.urlopen(f"{WIKI}/{pid}?expand=body.storage", timeout=30) as r:
            storage = json.load(r)["body"]["storage"]["value"]
    except Exception as e:  # noqa: BLE001 - the wiki is optional
        log(f"wiki: {e}")
        return "", ""
    text = html.unescape(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", storage)))
    return text, f"https://openedx.atlassian.net/wiki/spaces/COMM/pages/{pid}"


def mentions(text: str, repo: str, number: int) -> bool:
    short = repo.split("/")[-1]
    pats = [rf"{re.escape(repo)}/(pull|issues)/{number}\b", rf"{re.escape(short)}[^\n]{{0,40}}#{number}\b",
            rf"\bDEPR[ -]?#?{number}\b"]
    if repo == PLATFORM:
        pats.append(rf"edx-platform/(pull|issues)/{number}\b")
    return any(re.search(p, text) for p in pats)


def names_in(pr: dict) -> set[str]:
    return set(CAPS_NAME.findall(pr["title"])) | set(CAPS_NAME.findall((pr.get("bodyText") or "")[:3000]))


# ---------------------------------------------------------------- report ----

def report(window: dict, release: str | None, tickets: list[dict], prs: list[dict], cov: dict) -> str:
    L = []
    L.append(f"# Release-note candidates: {window['since'][:10]} to {window['until'][:10]}")
    L.append("")
    L.append(f"Window start: merge-base of master and `{window['branch']}` on {PLATFORM}, "
             f"commit `{window['sha'][:10]}` ({window['when'][:10]}, \"{window['subject']}\").")
    if release:
        L.append(f"Upcoming release: **{release}**. Coverage checked against "
                 f"docs.openedx.org `{release}/dev_op_release_notes.rst` + `feature_release_notes.rst`"
                 + (f" and the wiki page {cov['wiki_url']}" if cov.get("wiki_url") else " (no wiki page found)") + ".")
    L.append("")

    L.append(f"## DEPR tickets touching the window ({len(tickets)})")
    L.append("")
    L.append("`PRs` is PRs merged in the window / all PRs that mention the ticket. A Plan Completed "
             "ticket closed in the window with 0 PRs in it needs a human to find where the removal landed.")
    L.append("")
    for status, meaning in (
        ("Plan Completed", "removal finished: belongs in Deprecations & Removals"),
        ("Breaking Changes Unblocked", "removal may have landed in the window: check the PRs"),
        ("Transition Unblocked", "replacement ready, old path still works: announce the deprecation"),
    ):
        rows = sorted((t for t in tickets if t["status"] == status), key=lambda t: t["closed_at"] or "")
        if not rows:
            continue
        L.append(f"### {status} ({len(rows)}): {meaning}")
        L.append("")
        L.append("| ticket | closed | PRs | notes | wiki | title |")
        L.append("|---|---|---|---|---|---|")
        for t in rows:
            flag = " **no PR found**" if status == "Plan Completed" and t["closed_in_window"] and not t["prs_in_window"] else ""
            L.append(f"| [{t['repo'].split('/')[-1]}#{t['number']}]({t['url']}) | "
                     f"{(t['closed_at'] or '')[:10]} | {len(t['prs_in_window'])}/{len(t['prs'])} | "
                     f"{'yes' if t['in_notes'] else 'no'} | {'yes' if t['in_wiki'] else 'no'} | {t['title']}{flag} |")
        L.append("")

    flagged = [p for p in prs if p["signals"]]
    uncovered = [p for p in flagged if not (p["in_notes"] or p["in_wiki"])]
    L.append(f"## Flagged PRs ({len(flagged)} of {len(prs)} merged; {len(uncovered)} not yet in notes or wiki)")
    L.append("")
    L.append("Signal counts: " + ", ".join(f"{k} {v}" for k, v in Counter(s for p in flagged for s in p["signals"]).most_common()))
    L.append("")
    order = ["depr", "breaking", "settings", "migration", "label", "removal-words", "toggle-words", "docs-touched"]
    strength = lambda p: min(order.index(s) for s in p["signals"])  # noqa: E731
    for group, title in (
        (lambda p: not (p["in_notes"] or p["in_wiki"]), "### Not covered yet"),
        (lambda p: p["in_notes"] or p["in_wiki"], "### Already mentioned in the notes or wiki"),
    ):
        rows = sorted((p for p in flagged if group(p)), key=lambda p: (strength(p), p["mergedAt"]))
        L.append(title)
        L.append("")
        L.append("| PR | merged | signals | where | title |")
        L.append("|---|---|---|---|---|")
        for p in rows:
            where = "+".join(w for w, ok in (("notes", p["in_notes"]), ("wiki", p["in_wiki"])) if ok) or "-"
            L.append(f"| [{p['repo'].split('/')[-1]}#{p['number']}]({p['url']}) | {p['mergedAt'][:10]} | "
                     f"{' '.join(p['signals'])} | {where} | {p['title'].replace('|', '/')} |")
        L.append("")
    return "\n".join(L)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--since", help="window start, YYYY-MM-DD or ISO datetime (default: last release cut)")
    ap.add_argument("--until", help="window end (default: now)")
    ap.add_argument("--repo", action="append", default=[], help="extra repo (owner/name); repeatable")
    ap.add_argument("--release", help="upcoming release name for the coverage check")
    ap.add_argument("--json", help="save everything collected to this file")
    ap.add_argument("--no-coverage", action="store_true")
    ap.add_argument("--no-board", action="store_true", help="skip the DEPR board (faster)")
    a = ap.parse_args()

    cut = find_cut()
    since = parse_when(a.since) if a.since else parse_when(cut["when"])
    until = parse_when(a.until) if a.until else dt.datetime.now(dt.timezone.utc)
    window = {**cut, "since": since.isoformat(), "until": until.isoformat()}
    log(f"window: {since.isoformat()} -> {until.isoformat()} (cut: {cut['branch']} @ {cut['sha'][:10]})")

    release = a.release or (None if a.no_coverage else next_release_from_docs())

    tickets = [] if a.no_board else board_tickets(since)
    repos = [PLATFORM] + [r for r in a.repo if r != PLATFORM]

    def tickets_for(url: str) -> list[str]:
        return sorted({f"{t['repo']}#{t['number']}" for t in tickets for q in t["prs"] if q["url"] == url})

    prs: list[dict] = []
    for repo in repos:
        for p in merged_prs(repo, since):
            if parse_when(p["mergedAt"]) > until:
                continue
            p["repo"] = repo
            p["signals"] = signals(p)
            p["depr_tickets"] = tickets_for(p["url"])
            if p["depr_tickets"] and "depr" not in p["signals"]:
                p["signals"].insert(0, "depr")
            prs.append(p)
    # PRs in other repos that a DEPR ticket points at come in on their own,
    # without scanning the whole repo they live in
    seen = {p["url"] for p in prs}
    for t in tickets:
        for q in t["prs_in_window"]:
            if q["url"] in seen or parse_when(q["merged_at"]) > until:
                continue
            seen.add(q["url"])
            prs.append({"number": q["number"], "title": q["title"], "url": q["url"], "bodyText": "",
                        "mergedAt": q["merged_at"], "repo": q["repo"], "labels": {"nodes": []},
                        "files": {"nodes": []}, "signals": ["depr"], "depr_tickets": tickets_for(q["url"])})

    cov: dict = {}
    notes = wiki = ""
    if release and not a.no_coverage:
        notes = docs_text(release)
        wiki, cov["wiki_url"] = wiki_text(release)
    for t in tickets:
        t["in_notes"] = mentions(notes, t["repo"], t["number"])
        t["in_wiki"] = mentions(wiki, t["repo"], t["number"])
    for p in prs:
        names = names_in(p) if "settings" in p["signals"] else set()
        p["in_notes"] = mentions(notes, p["repo"], p["number"]) or any(n in notes for n in names)
        p["in_wiki"] = mentions(wiki, p["repo"], p["number"]) or any(n in wiki for n in names)

    if a.json:
        with open(a.json, "w") as f:
            json.dump({"window": window, "release": release, "tickets": tickets, "prs": prs, "coverage": cov}, f, indent=1)
        log(f"saved {a.json}")
    print(report(window, release, tickets, prs, cov))


if __name__ == "__main__":
    main()
