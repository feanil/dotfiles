# Repo profile: `openedx/xblock-lti-consumer`

- **Fix-delivery shape:** package release (pip package
  `lti-consumer-xblock`, consumed by openedx-platform). See "Fix-Delivery
  Shapes" in `workflow.md`.
- **Default backport scope:** every release line pinned by a supported
  openedx-platform branch, sumac through verawood (decided on
  GHSA-q9g7-wrr6-58xw, matching forum).
- **`patched_versions` form:** one `vulnerabilities[]` row per release
  line, semver ranges, e.g. `>= 9.14.0, < 9.16.2` → `9.16.2`.
- **Advisory package fields:** ecosystem `pip`, package
  `lti-consumer-xblock` (PyPI name; the repo is `xblock-lti-consumer`, the
  import package `lti_consumer`).

## Branch model

- Upstream has only `master` (plus a stale `release-candidate` and feature
  branches). Release lines are cut on demand from the pinned tag as
  `release/<x.y>.x`.
- Tags are `vX.Y.Z`.
- Platform pins: `git grep '^lti-consumer-xblock==' origin/<branch> --
  requirements/edx/base.txt` (pip-compiled branches); master in `uv.lock`
  (specifier `>=11.0.0`, no exact pin in `base.txt`). As of November
  2026: sumac 9.11.3, teak 9.13.4, ulmo 9.16.1, verawood 11.3.1.
- Release lines cut for GHSA-q9g7-wrr6-58xw: `release/9.11.x` (v9.11.3),
  `release/9.13.x` (v9.13.4), `release/9.16.x` (v9.16.1),
  `release/11.3.x` (v11.3.1). They keep the pre-11.5 layout and tooling
  below.

## Install, test, lint

- **Release lines (< 11.5):** `uv venv --python <py> .venv`, then
  `uv pip install -r requirements/test.txt -r requirements/quality.txt`
  plus `'setuptools<81'` (xblock 4.x and edx-lint import `pkg_resources`,
  which setuptools 81+ dropped; uv venvs ship no setuptools). CI python:
  9.11.x 3.8/3.11, 9.13.x and 9.16.x 3.11/3.12, 11.3.x 3.12.
- **master (>= 11.5.0):** `src/lti_consumer/` layout, `pyproject.toml` +
  `uv.lock`, no `requirements/`; CI python 3.12, django52. Install
  `uv sync --locked --group test --group quality`; run with `uv run
  --locked python ./test.py --noinput <dotted.path>` and `uv run --locked
  pycodestyle src/lti_consumer` / `pylint --rcfile=pylintrc
  src/lti_consumer`.
- Runner `.venv/bin/python ./test.py --noinput <dotted.path>`
  (`mkdir -p var` first; no pytest). Targeted suite for the AGS/NRPS
  views: `lti_consumer.tests.unit.plugin` (about 150 tests, 2-3 min).
- Lint `pycodestyle --config=.pep8 lti_consumer`, `pylint
  --rcfile=pylintrc lti_consumer` (`src/lti_consumer` on master;
  `make quality` has the paths).

## Release mechanics

Two regimes since v11.5.0 (`f8c0915`).

- **Release lines (< 11.5):** `__version__` is hardcoded in
  `lti_consumer/__init__.py`; bump it in a `chore: bump version to X.Y.Z`
  commit that turns the `Unreleased` CHANGELOG entry into a dated section
  (`~~~` underline for Unreleased on 9.x, `---` on 11.3.x; sections use
  `---`). The tag-push publish (`.github/workflows/pypi-publish.yml`,
  `on: push: tags: '*'`) **is dead since v11.5.0 deleted that file from
  master**: GitHub dropped it from the workflow registry and a tag push on
  a release line triggers nothing. Release a line by hand:
  `git archive <tag> | tar -x -C <dir>`, `python -m build`, `twine check`,
  then someone with upload rights on the PyPI project uploads with twine,
  the token in an environment variable. Tag with
  `git tag -m <name> <name> <sha>`.
- **master (>= 11.5.0):** `.github/workflows/release.yml` runs
  python-semantic-release on every push to master after CI, tags, creates
  the GitHub release and publishes to PyPI by trusted publishing. The
  version comes from the tag (setuptools-scm; `__version__ =
  version(...)`), so no bump commit; the bump size comes from the
  conventional-commit type (`fix:` = patch). `CHANGELOG.rst` is still
  hand-maintained (`changelog: "false"`). A fork-button "Merge commit from
  fork" squash is not a conventional commit and cuts nothing; land the
  `fix:` commit itself (fast-forward fallback) or follow with a non-empty
  conventional commit.
