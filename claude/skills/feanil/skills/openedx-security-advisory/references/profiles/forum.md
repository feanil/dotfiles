# Repo profile: `openedx/forum`

- **Fix-delivery shape:** package release (pip package `openedx-forum`,
  consumed by openedx-platform). See "Fix-Delivery Shapes" in
  `workflow.md`.
- **Default backport scope:** every release line still pinned by a
  supported openedx-platform branch, not just the last two (decided on
  GHSA-c6fp-f54c-6cv4).
- **`patched_versions` form:** one `vulnerabilities[]` row per release
  line, semver ranges, e.g. `>= 0.3.0, < 0.4.1.post1` → `0.4.1.post1`.
- **Advisory package fields:** ecosystem `pip`, package `openedx-forum`
  (distribution name; the import package is `forum`).

## Branch model

- Upstream has only `master` plus feature branches. Release lines are
  created on demand from the pinned tags: `release/0.2.x` (sumac),
  `release/0.4.1.x` (teak, ulmo), `release/0.4.2.x` (verawood). Add a new
  `release/<x.y.z>.x` from the tag when a new line needs a fix.
- Tags have no `v` prefix before 0.4.4 (`0.2.0`), `v` prefix after
  (`v0.4.9`). Backport tags follow each line's existing style (no `v`).
- Which openedx-platform branch pins which version: see the platform
  profile (`git grep 'openedx-forum==' <branch> --
  requirements/edx/base.txt`; master in `uv.lock`). teak and ulmo also
  carry a `requirements/constraints.txt` cap (`openedx-forum<=0.4.1`,
  widened to `<0.4.2` for the `.post1`).
- Package layout moved from `forum/` (old lines) to `src/forum/` (master);
  cherry-picks need `format-patch` with the path rewritten, then
  `git am -3`.

## Temp private fork

- `gh api repos/openedx/forum/security-advisories/<ghsa>/forks -X POST`;
  name `openedx/forum-ghsa-xxxx-xxxx-xxxx`, default branch `master`.
- Backport PRs on the fork need the base branch to exist on the fork: push
  the public `release/*` branch to the fork (same SHA) when opening them.

## Install and tests

```
uv venv .venv --seed --python 3.12
uv pip install -e . -r requirements/test.txt -r requirements/quality.txt
make test              # unit; excludes tests/e2e (norecursedirs)
make test-quality      # black (at the line's own pin), isort, pylint, etc.
make test-e2e          # needs docker services (Mongo, ES/Meilisearch)
```
- **Run `make test-e2e` before merging.** It is excluded from plain
  pytest, needs docker, and CI does not run on the fork; its absence
  blocked the first GHSA-c6fp-f54c-6cv4 master release.
- Release lines' tox `py`/`e2e` envs leave Django unpinned; they break on
  Django 6 + pinned DRF (pre-existing). Pin `[testenv:e2e]` to the line's
  `quality.txt` Django range and drop `py` from the matrix on backport
  PRs.

## Release mechanics

- `master`: python-semantic-release on push to `master` (`release.yml`),
  builds, tags `vX.Y.Z`, GitHub release, PyPI via OIDC trusted publishing.
  **Merging the master PR publishes immediately**, but advisory merges
  land as "Merge commit from fork" subjects that semantic-release cannot
  parse, so a follow-up conventional commit (non-empty, `fix:` or `fix!:`
  with a `BREAKING CHANGE:` footer as the change warrants, rebase merged)
  is needed to cut the release. Dry-run with
  `semantic-release --noop version --print` on a scratch clone.
- Release lines: `__version__` is hardcoded in `forum/__init__.py`; bump
  it plus a CHANGELOG "Security" entry linking the GHSA, then `uv build` +
  `twine check` + `twine upload` by hand from a clean detached checkout of
  the public merged SHA. Tag that build commit. When the next patch number
  is already taken on a later line, use a four-part version (`0.4.1.1`
  sorts between `0.4.1` and `0.4.2`; `==0.4.1` pins must be edited to
  match); see `workflow.md`, "Package release". Earlier releases used
  `.postN`.
- `MANIFEST.in` ships only the `forum` package plus top-level docs, so
  CI/test-only commits after the build do not change the artifacts.
- After upload: openedx-platform pin bumps on every consuming branch as
  direct pushes (skill standing rules), master via
  `make upgrade-package package=openedx-forum` with uv 0.11.x.

## Quirks

- The LMS mounts the forum's HTTP API under `/forum/` via the plugin URL
  config; since the 0.5.0 / `.post1` releases it is off unless
  `FORUM_ENABLE_HTTP_API` is set.
