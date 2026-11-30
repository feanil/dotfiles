# Repo profile: `openedx/xblocks-core`

Core XBlocks (Problem, Text, Video, ...) extracted from openedx-platform.
Was `openedx/xblocks-contrib` until the rename (0.x tags carry the old
`xblocks_contrib/` package path; `v1.0.0`+ use `src/`). Filled at the
GHSA-9mm6-78wg-c88r intake; `TBD` where not yet exercised.

- **Fix-delivery shape:** package release (see "Fix-Delivery Shapes" in
  `workflow.md`). Capa problem code moved here from openedx-platform in
  March 2026 (platform `cd733fee2f`), so **ulmo still carries the in-tree
  copy** in `xmodule/capa/` and takes a branch backport on
  openedx-platform instead.
- **Default backport scope:** the lines openedx-platform pins:
  `release/verawood` → xblocks-contrib 0.16.1, `master` → xblocks-core
  2.x. Cut a `release/*` branch per line from the pinned tag when needed
  (`release/0.16.x`).
- **`patched_versions` form:** semver, one `vulnerabilities[]` row per
  release line.
- **Advisory package fields:** ecosystem `pip`, package `xblocks-core`
  (PyPI name; the 0.x line published as `xblocks-contrib`).

## Branch model

- `main` only. Tags `v<semver>` since 1.0, bare `<semver>` before
  (`0.16.1`).
- Releases are cut by python-semantic-release on push to `main`
  (`.github/workflows/release.yml`), then published to PyPI by the same
  workflow. Commit type drives the bump; a fork-button squash "Merge
  commit from fork" does not parse, so a fix landing that way needs a
  conventional-commit title or a manual release.
- Which named release pins which version: `git grep -E
  '^xblocks-(core|contrib)==' origin/release/<name> --
  requirements/edx/base.txt` in the platform clone; master pins in
  `uv.lock`.

## Temp private fork

- Create: `gh api repos/openedx/xblocks-core/security-advisories/<ghsa>/forks -X POST`
- Name: `openedx/xblocks-core-ghsa-xxxx-xxxx-xxxx`, default `main`
  (matches upstream).
- Remote name in the clone: `ghsa-xxxx-xxxx-xxxx`.

## Install

Python 3.12 (`requires-python >=3.12`), `uv` with `uv.lock`:
```
uv venv .venv --seed --python 3.12
uv sync --group ci
```
(`make requirements` is the Makefile's version.) Depends on `edx-codejail`
and `openedx-calc`.

## Backend services

TBD. Tests run under `test_settings` via tox; no services declared in
`python-tests.yml`.

## Tests

CI matrix (`.github/workflows/python-tests.yml`): Python 3.12 × tox envs
`quality`, `docs`, `django42`, `django52`. Locally:
```
uv run tox -e py312-django52 -- src/xblock_problem/capa/tests/test_responsetypes.py
```
Plain pytest with `DJANGO_SETTINGS_MODULE=test_settings` should also
work: TBD.

## Quality checks

```
make quality          # ruff lint + format check, per Makefile
```
`commitlint.yml` enforces conventional commit titles on PRs.

## Release mechanics / downstream

Fix → `main` → semantic-release tags and publishes → bump the pin in
openedx-platform (`make upgrade-package package=xblocks-core` on master;
`requirements/edx/base.txt` on release branches). For the 0.16.x line, a
release branch and a PyPI release under the old `xblocks-contrib` name:
TBD whether the release workflow handles that.

## Quirks

- The capa `safe_exec` here is remote-only since PR #222; it raises
  `ImproperlyConfigured` without a Codejail service. ulmo's in-platform
  copy may still fall back to in-process exec.
