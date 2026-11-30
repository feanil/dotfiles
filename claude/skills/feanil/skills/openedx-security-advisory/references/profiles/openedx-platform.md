# Repo profile: `openedx/openedx-platform`

- **Fix-delivery shape:** branch backport (`workflow.md`, Fix-Delivery
  Shapes).
- **Default backport scope:** the two supported named releases
  (`release/ulmo` + `release/verawood` as of late 2026). Older lines only
  on request.
- **`patched_versions` form:** named-release range, `>= ulmo`.
- **Advisory package fields:** ecosystem `pip`, package `openedx-platform`.

## Branch model

- `master` is the development branch.
- Named releases: current ones are `release/<name>` (`release/teak`,
  `release/ulmo`, `release/verawood`); older ones are
  `open-release/<name>.master` (`open-release/sumac.master` and earlier) or
  `named-release/<name>` (very old). `aspen`, the first release, has only
  tags. Release tags look like `open-release/redwood.1`, `release/ulmo.4`.
- Earliest named release containing a commit: `git tag --contains <sha> |
  sort -V | head`, then map the tag to its release name.
- Which named release pins which version of a dependency (forum, aspects,
  XBlocks): `git grep '<package>==' <branch> --
  requirements/edx/base.txt`. `master` pins live in `uv.lock`
  (`requirements/edx/*.txt` are generated compatibility exports; never
  hand-edit them on master).

## Temp private fork

- Create: `gh api repos/openedx/openedx-platform/security-advisories/<ghsa>/forks -X POST`
- Name: `openedx/openedx-platform-ghsa-xxxx-xxxx-xxxx`. **The API response
  says default branch `main`, but the fork's actual default is `master`**;
  PRs target `master`.
- A fresh fork rejects pushes for ~15+ minutes (SSH "could not read from
  remote", then `fatal error in commit_refs`); once it provisioned into a
  broken state and had to be deleted and recreated from the advisory page.
- Remote name in the clone: `ghsa-xxxx-xxxx-xxxx`.
- The fork's merge button is often broken (seen on GHSA-95xv-3c54-c3pw,
  GHSA-g266-6v7f-j465, GHSA-c6xg-fh3c-vvhh); the fallback is a direct
  fast-forward push of the reviewed commits to the `openedx/openedx-platform`
  branches.

## Install

**`master`** (on `uv` since September 2026; `pyproject.toml` + `uv.lock`):
```
uv venv .venv --seed --python 3.12
uv sync --group development --group ci --frozen
```
(`--no-default-groups --group testing` for a testing-only env; see
`Makefile`.)

**`release/ulmo`, `release/verawood` and older** (pip-compiled requirement
files). Create the venv as above, then from inside the worktree:
```
uv pip install -r requirements/pip-tools.txt -r requirements/edx/development.txt -e .
```
- pip-tools must be on the list so the right setuptools is in scope before
  the rest resolves.
- `-e .` picks up entrypoints (XBlocks, Django apps registered via
  setup.py / pyproject.toml).
- `uv` auto-detects the active `.venv`.
- ulmo and older lines (teak, sumac) have needed `-r requirements/pip.txt`
  first (a setuptools with `pkg_resources`; otherwise pytest fails
  importing `fs`). verawood has no `requirements/pip.txt` and doesn't need
  it. teak and sumac have also needed a build constraint `setuptools<81`
  for `loremipsum`, and the `-e git+...proctortrack` line made
  non-editable in a scratch copy of `development.txt`. None of these touch
  tracked files.
- Python: 3.12 on master/verawood, 3.11 on ulmo and teak.
- Regenerating the master lock for a pin bump: `make upgrade-package
  package=<name>` with **uv 0.11.x** (0.12+ rewrites every `uv.lock` to
  `revision = 5`, which the CI consistency check flags).

**Bootstrap pip-tools before `make upgrade`** on release branches (pip 26
is incompatible with old pinned pip-tools):
```
pip install "pip-tools>=7.5"
pip-compile --upgrade -o requirements/<pip-tools-output>.txt requirements/<pip-tools-input>.in
make upgrade
```
The files may be `pip-tools.txt`/`.in` or `pip_tools.txt`/`.in`; read
`requirements/` first.

## Backend services

Tests that touch the modulestore or forum need MongoDB and MySQL (and for
some suites Memcached / Elasticsearch / Meilisearch) running locally.
Check before any run; if down, stop and ask the maintainer to start them.

## Live reproduction target

A local Tutor instance (`tutor dev` or `tutor local`), not a source
`runserver` from a worktree: a `runserver` leaves `staticfiles/`,
`media_root/`, `data/` and `*.logs` behind and tempts path edits under
`envs/`. curl-level checks can run directly; browser-driven POCs (XSS) are
usually handed to the maintainer to run.

## Tests

Run from inside the worktree with its own `.venv`:
```
export PYTEST_ADDOPTS="--disable-warnings --no-header --tb=short"
.venv/bin/pytest <path/to/tests> -n 2
```
- Apps mounted on both LMS and Studio (contentserver, `debug/`, xblock
  handlers) run under **both** `lms.envs.test` and `cms.envs.test` in CI
  (see `unit-test-shards.json`); run both locally.
- `lms.envs.test` sets `ENABLE_DISCUSSION_SERVICE=False`; discussion URL
  tests need it overridden before `lms.urls` is imported.
- **Backport gotcha: flattened `FEATURES` flags.** master has moved several
  `FEATURES[...]` entries to top-level settings
  (`ENABLE_DISCUSSION_SERVICE`, `ENABLE_SPECIAL_EXAMS`, `LICENSING`,
  `ENABLE_XBLOCK_VIEW_ENDPOINT`, ...); ulmo and verawood still read
  `settings.FEATURES`. A master test using `@override_settings(FLAG=...)`
  is silently ineffective on the branches and may import a name the branch
  lacks. Check every cherry-picked `override_settings` against the
  branch's `lms/envs` and `lms/urls.py` (this bit GHSA-3gx3-8wpj-4qc2; its
  backport test class patches `FEATURES` instead).
- Write long test runs to a log file instead of piping through `tail`, so
  tracebacks survive.
- Throwaway repro tests live in the worktree, untracked, and are deleted
  before commit.

## Quality checks

CI does not run on the private fork, so run these before pushing:
```
.venv/bin/ruff check .          # whole repo on master; it is fast
.venv/bin/pylint <matrix path>  # path from .github/workflows/pylint-checks.yml
```
- Find the pylint job covering each changed file in
  `.github/workflows/pylint-checks.yml`. `lms/urls.py` is not in the
  matrix.
- On backport branches ruff config differs and older lines carry lint
  debt: scope to the changed files (`ruff check <files>`). ulmo's test deps
  lack ruff; pylint still runs there.
- pycodestyle also runs in CI on release branches (ulmo has flagged
  E302/E303 from earlier backports merged without CI).

## Public CI on release branches

Seen on pin-bump work in October 2026: sumac "Compile requirements" fails
on upstream `common_constraints.txt` drift (carry dropped caps in the
branch's own `requirements/constraints.txt`); teak static-assets check
needs `requirements/pip.txt` installed before `assets.txt`; RTD docs builds
on sumac/teak fail for unrelated reasons.
