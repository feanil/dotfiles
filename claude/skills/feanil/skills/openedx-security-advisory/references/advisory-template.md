---
title: <advisory title>
ghsa: GHSA-xxxx-xxxx-xxxx
repo: <owner>/<repo>
status: active
stage: triaging
stage_note: "<date of the last stage change, and why if it helps>"
severity: "<band score> — <CVSS:4.0/... vector>, CWE-<n> (<posted | proposed | reporter's>)"
links: [https://github.com/<owner>/<repo>/security/advisories/GHSA-xxxx-xxxx-xxxx]
next: "<one line; the only place this lives>"
updated: YYYY-MM-DD
---
# GHSA-xxxx-xxxx-xxxx — "<advisory title>"

- Advisory: https://github.com/<owner>/<repo>/security/advisories/GHSA-xxxx-xxxx-xxxx
- Repo: `<owner>/<repo>` — profile `profiles/<repo>.md`
- GitHub: state `<triage | draft | published>`; reporter <login / org>; <CVE requested? deadline?>
- Email: <security@ list archive link, when the report came by email>
- Worktree: `<repo>-<ghsa4>` (<branch>); fork remote `ghsa-xxxx-xxxx-xxxx`
- PRs: #1 master <url> (<PR-open | ready-for-review | approved>), #2 <release> <url>, #3 <release> <url>
- Reviewer: <login, date they took it>
- Related: none | <GHSA ids and how>

## Reporter's claim

Two to four sentences in our words: entry point, cause, impact as reported,
reporter's score. Note whether the POC hits the real surface or only the
function.

## Notes

Verified execution path (entry point → vulnerable line), discrepancies from
the report, sibling sweep result, constraints on exploitability. Permalinks
pinned to a SHA, not `path:line`. `Reproduced:` or `Verified by reading:`,
one or the other.

## Affected branches

When the code arrived, earliest named release containing it, which supported
branches still carry it, proposed backport scope.

## Verdict

`real` / `duplicate` / `false-positive` / `needs-more-info`, with the GATE 1
approval date. Subagents write `Proposed verdict:` instead and leave `stage`
at `triaging`.

## Analysis

The approved GATE 1 writeup, as PATCHed onto the advisory. (`## Refutation`
instead for duplicate / false-positive: the closure comment text.)

## CVSS

The posted vector and score, then a table with full metric and value names
and one line of reasoning each. Neighbouring values for any metric that was
in doubt and who decided.

## Fix

The GATE 2 paragraph: vulnerability, fix, one rejected alternative, the
regression test. Link the design file if there is one. Dry-run cherry-pick
results per backport target.

## Open questions

For the reporter, the repo maintainers, or decisions waiting on the
maintainer running the advisory.

## Log

One line per state change or decision, dated, newest last. Decisions in
the decider's words. Test counts, lint output and SHAs that are already in
the PR stay out.

- YYYY-MM-DD: ...
