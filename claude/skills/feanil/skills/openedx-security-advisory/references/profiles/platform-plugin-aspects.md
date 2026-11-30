# Repo profile: `openedx/platform-plugin-aspects`

- **Fix-delivery shape:** package release, but with **per-named-release git
  branches and tags** rather than PyPI versions (as handled on
  GHSA-hm6j-7x8q-5hqw by the repo maintainer). See "Fix-Delivery Shapes"
  in `workflow.md`.
- **Default backport scope:** every named-release branch the plugin
  maintains (GHSA-hm6j-7x8q-5hqw went to redwood, sumac, teak, ulmo,
  verawood + main).
- **`patched_versions` form:** the fix git tags, one per line
  (`open-release/redwood.3.1, ... release/verawood.1.1`), because
  `__version__` is unchanged at each tag and no semver can express it.
  Note on the advisory that scanners matching on semver will not see the
  fix.
- **Advisory package fields:** ecosystem `pip`, package
  `platform-plugin-aspects`.

## Branch model

- `main` is the development branch (protected: `openedx/cla` + 1 review;
  `openedx/cla` never reports on the fork, so fork PRs show `UNSTABLE`).
- Named-release branches: `open-release/redwood.master`,
  `open-release/sumac.master`, `release/teak`, `release/ulmo`,
  `release/verawood`. Each carries its own version line (redwood 0.9.2,
  sumac 0.11.4, teak 1.1.0, ulmo 1.1.1, verawood 1.2.0, main 2.0.0 as of
  October 2026); versions on branches diverge from main's tags.
- Release tags per branch: `open-release/<name>.N[.M]`,
  `release/<name>.N[.M]`.
- Vulnerable range is semver against main's tags (`>= 0.7.0` on
  GHSA-hm6j-7x8q-5hqw); closing the range needs one `vulnerabilities[]`
  row per line.

## Temp private fork

- `gh api repos/openedx/platform-plugin-aspects/security-advisories/<ghsa>/forks -X POST`;
  name `openedx/platform-plugin-aspects-ghsa-xxxx-xxxx-xxxx`, default
  `main`.
- Cannot be deleted via API (403 "Must have admin rights"); it disappears
  at publication or via the advisory page.

## Install, tests, quality

```
uv venv .venv --seed --python 3.12
uv pip install -r requirements/test.txt -r requirements/quality.txt -e .
pytest
pylint platform_plugin_aspects; pycodestyle; pydocstyle; isort --check; black --check
```
- Old branches (redwood, sumac) need `setuptools<81` for `pkg_resources`
  and originally targeted older Pythons; `black --check` and two
  `test_filters.py` failures (`assertDictContainsSubset`, removed in
  py3.12) are pre-existing there. Compare against the unpatched base
  before attributing failures to the fix.
- Test-time permission shims can hide real behaviour: on
  GHSA-hm6j-7x8q-5hqw the `IsStaffOrReadOnly` stub denied at object level,
  so "non-staff denied" passed on unpatched code. Assert the permission
  class tuple as well.

## Release mechanics

- Fix lands per branch (fast-forward push when the fork button is broken),
  then the repo maintainer tags each branch; `main` is cherry-picked if it
  moved.
- Operators install from the git tag per the plugin's Tutor install guide
  (linked from the GHSA-hm6j-7x8q-5hqw advisory), not from PyPI.
