# Repo profile: `<owner>/<repo>`

Filled at intake from the repo's `Makefile`, `tox.ini`, `pyproject.toml`
and `.github/workflows/`. Unknowns are `TBD` until an advisory exercises
them; quirks are added as they bite.

- **Fix-delivery shape:** branch backport / package release / external
  package (`workflow.md`, Fix-Delivery Shapes).
- **Default backport scope:** which lines get the fix by default.
- **`patched_versions` form:** named-release range, semver rows per line,
  or fix tags.
- **Advisory package fields:** ecosystem `pip`, package name (PyPI name
  when it differs from the repo or import name).

## Branch model

Development branch, release-line branches and how they are cut, tag style,
how to find which supported openedx-platform branch pins which version.

## Temp private fork

Creation command, name, the fork's real default branch, quirks.

## Install

Commands per branch line, Python versions, anything older lines need.

## Backend services

What the tests need running (Mongo, MySQL, Elasticsearch, ...), or none.

## Tests

Targeted test command, CI matrix facts (suites plain pytest skips, dual
settings), how long the useful suites take.

## Quality checks

The lint commands CI runs, and how they differ on older lines.

## Release mechanics / downstream

How a fix reaches operators (branch head, PyPI release, tag), who or what
cuts the release, and the consumers whose pins need bumping.

## Quirks

Seen on past advisories, each with the published advisory it came from.
