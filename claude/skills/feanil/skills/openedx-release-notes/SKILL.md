---
name: openedx-release-notes
description: Draft the developer and operator release notes for the next Open edX named release from what has merged since the last release cut - collect the DEPR board tickets and the merged PRs in the window, flag the ones that need a note (DEPR references, breaking markers, settings and toggle files, migrations, removals), mark which are already in the docs.openedx.org draft or the release wiki page, and draft the missing entries in the docs' own style. Use when asked to "draft the release notes", "what's changed since the last release", "what needs a release note", "release notes gaps", "sweep for release notes", or to check a DEPR against what shipped. Runs any time, not only at release cut, so each run tests the pipeline; misses go in misses.md so the signals improve.
---

# Open edX release notes from the last cut to today

The release notes for a named release live in
`openedx/docs.openedx.org` under `source/community/release_notes/<release>/`:
`dev_op_release_notes.rst` (operators and developers) and
`feature_release_notes.rst` (product). The Build-Test-Release working group
writes them at cut time from a per-release wiki page ("<Release> -
Operator/Dev Notes") that developers are meant to fill in, and from a
settings/toggles diff. Deprecations follow OEP-21 and are tracked on the
DEPR board, openedx org project 9. None of those sources is checked against
the others, so entries get lost. This skill produces the draft and the gap
list from the sources directly, and can run at any point in the cycle.

Everything read is public. Nothing here posts anywhere: the output is a
local draft for whoever writes the notes.

## 1. Collect

```
uv run <this dir>/scripts/collect.py --json <scratch>/notes.json > <scratch>/report.md
```

Options: `--since DATE` to override the window start, `--repo owner/name`
(repeatable) to scan more repos than openedx-platform, `--release NAME` if
the docs index does not name the upcoming release yet, `--no-board` for a
quick PR-only pass. Takes a few minutes: about 500 PRs per repo per cycle
and two API calls per DEPR ticket.

The window starts at the **merge-base of `master` and the newest
`release/<name>` branch** on openedx-platform. The branch tip and the
`release/<name>.N` tags are wrong for this: they carry backports and
security fixes made after the cut. Release names are alphabetical, so the
newest branch is the lexically greatest. Branches before Teak used
`open-release/<name>.master`; they are ignored.

The report has two parts:

- **DEPR tickets touching the window**, grouped by board status. Plan
  Completed is a finished removal; Breaking Changes Unblocked may have
  landed removals in the window; Transition Unblocked is a deprecation to
  announce. Each row shows PRs merged in the window over PRs that mention
  the ticket at all, and whether the docs draft or the wiki page already
  cites the ticket. A Plan Completed ticket closed in the window with no
  PR is marked: the removal landed somewhere that never linked the ticket.
- **Flagged PRs**, split into not-yet-covered and already-mentioned.
  Signals, strongest first: `depr` (mentions a DEPR ticket, or a ticket
  mentions it), `breaking` (`type!:` title or `BREAKING CHANGE` body),
  `settings` (touches `envs/common.py` and friends), `migration`, `label`,
  `removal-words` (remove/drop/delete/deprecate in the title),
  `toggle-words`. `docs-touched` is an annotation only.

Coverage is matched by PR or issue number and, for settings PRs, by the
ALL_CAPS names in the title and body. It says "already mentioned", not
"already written up well".

## 2. Triage the report

Work down the not-covered list in signal order. Known noise:

- `breaking` on `fix(deps):` bumps: Renovate pastes upstream release notes
  with their own BREAKING CHANGE lines. Skip unless the bump is a major
  Python or Node runtime, Django, or a package operators configure.
- `depr` on the FC-0118 API standardisation PRs: they say a DEPR will
  follow for the old endpoints. Note the new endpoints once, under
  Developers, and the DEPR when it exists.
- `removal-words` on refactors that delete dead code or test fixtures.
- `settings` on PRs that only reorder or comment `envs/common.py`.

What always needs an entry: a setting or toggle added, removed or with a
changed default; a URL or API removed or moved; a management command added
or removed; a required manual step (data migration, cron job, re-index);
a repo archived or a package merged into another; anything a DEPR ticket
says is removed. When unsure, open the PR (`gh pr view <url> --json
title,body,files`) and read the DEPR ticket's Removal and Replacement
fields (in the JSON under `tickets[].removal` / `.replacement`).

## 3. Draft the entries

Write `<scratch>/draft.rst` in the style of the existing
`dev_op_release_notes.rst` pages (read the latest one first; Verawood is a
good model). Sections in the docs' order: Breaking Changes, Migrations to
be aware of, Deprecations & Removals, Administrators & Operators,
Developers, Known Issues. One bullet per change:

```rst
* **<What changed, as a bold lead sentence.>** <One or two sentences on what
  it was and what it is now.> See `<repo> PR #<N> <url>`_ and `DEPR #<N>
  <url>`_.

  **Action for operators:** <the concrete step, or "none" if there is one
  and it is worth saying so>.
```

Link the PR and the DEPR ticket on every entry; the Verawood notes had
thirteen removals and no ticket links, and that is the gap this exists to
close. Name settings and toggles exactly, with their old and new defaults.

Before writing an entry, check the PR was not also backported to the
previous release branch (search `is:pr base:release/<previous> <title>` or
look for "[Backport]" PRs naming it). A backported change already shipped;
list it in gaps instead of drafting it silently. Wiki entries are leads,
not facts: confirm the PR they cite has merged.

Write `<scratch>/gaps.md` alongside it, in plain markdown (`##` headings,
`-` bullets, links, `code`, `**bold**`; that is all the renderer reads):

- Wiki entries citing PRs that have not merged.
- Changes also backported to the previous release.
- Plan Completed tickets with no PR in the window: someone has to find
  where the removal landed, or move the ticket back.
- Removal PRs that do not link their DEPR ticket, and removals with no
  ticket at all.
- What was left out on purpose and why (added and removed in the same
  window, dependency-bump noise).
- Collector fixes made during the run.

## 4. Render and publish

```
uv run <this dir>/scripts/render.py --rst <scratch>/draft.rst --gaps <scratch>/gaps.md \
    --json <scratch>/notes.json -o <scratch>/notes.html
```

The page shows each section formatted for reading, not as raw RST, with
a "Copy RST" button per section, "Copy all RST", and the gaps below. When the Artifact tool is available, publish
`notes.html` as an artifact and give the link; republish to the same path
on later runs so the link stays the same. Otherwise hand over the HTML
file.

Do not open a PR against docs.openedx.org or edit the wiki unless asked;
when asked, the draft goes in as a PR to
`source/community/release_notes/<release>/`.

## 5. Record misses

Every run is a test of the pipeline. When a human finds a change the
report did not flag, or flagged under the wrong signal, add a line to
`misses.md` next to this file: the PR, what it changed, why the signals
missed it. Then fix `signals()` in `collect.py` so the next run catches
it. When the miss is upstream of the script (a PR that never linked its
ticket, a ticket that never recorded its PRs), say so in `gaps.md`; that
is feedback for the DEPR process, not for the script.

## What this does not cover

- Changed defaults of existing settings and toggles. That needs the
  settings/toggles XML diff from
  `openedx/wg-build-test-release/release-scripts/toggles-diffs`, built from
  two docs builds of openedx-platform. Run it separately at cut time.
- Product-facing notes (`feature_release_notes.rst`): the flagged PRs are
  a starting point, but product notes come from the release planning
  process, not the git log.
- Repos other than openedx-platform unless passed with `--repo`, apart
  from PRs that a DEPR ticket points at, which come in on their own.
