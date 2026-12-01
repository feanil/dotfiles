# Repo profile: `openedx/xblock-in-video-quiz`

- **Fix-delivery shape:** package release from `master` only (pip package
  `invideoquiz-xblock`). openedx-platform does not depend on it on any
  branch (nothing in `requirements/`, `uv.lock` or `pyproject.toml` on
  master, verawood or ulmo, checked November 2026); operators install it
  themselves. So there are no release lines to cut and no platform pins to
  bump. See "Fix-Delivery Shapes" in `workflow.md`.
- **Default backport scope:** none; one release from `master`.
- **`patched_versions` form:** the first fixed version **on PyPI**, with
  `vulnerable_version_range` `<= <last unfixed tag>`. A tag that holds the
  fix but never reached PyPI does not count (GHSA-m524-mjj2-h7q3: range
  `<= 2.0.1`, patched `2.0.3`, because 2.0.2 failed to upload).
- **Advisory package fields:** ecosystem `pip`, package `invideoquiz-xblock`
  (repo `xblock-in-video-quiz`, import package `invideoquiz`).

## Branch model

- `master` only. Old `release/v0.1.x` tags; tags since 2.0.0 are bare
  `X.Y.Z` (semantic release `tag_format = "{version}"`); 2.0.1 also has a
  stray `v2.0.1` tag on the same commit.

## Install, test, lint

- `src/invideoquiz/` layout, `pyproject.toml` + `uv.lock`, Python >= 3.12.
- `tox` (with `tox-uv`) runs everything: `django42`, `django52`,
  `coverage`, `quality`. `uvx --with tox-uv tox` works with no global tox.
  `make test`, `make quality`.
- Quality is `pycodestyle src/invideoquiz/`, `pylint src/invideoquiz/`,
  and since 2.0.3 a `python -m build` plus `twine check --strict` on the
  result. No JS linter and no JS tests.
- The suite is small (5 tests as of 2.0.3); a full `tox` run takes under
  a minute.

## Release mechanics

- `.github/workflows/release.yml` runs python-semantic-release on a push
  to `master` after the test jobs: tags `X.Y.Z`, creates a GitHub release
  with `dist/*` (built by `python -m build`, the `build_command` in
  `pyproject.toml`), then a `publish_to_pypi` job uploads with PyPI
  trusted publishing (`id-token: write`, no token). The bump size comes
  from the conventional-commit type (`fix:` = patch).
- **The PyPI upload runs `twine check`, and a failure leaves a tag and a
  GitHub release with no PyPI upload.** 2.0.1 (tagged by hand) and 2.0.2
  (README failed `twine check`) never reached PyPI. A re-run cannot fix a
  bad long description, since the tag is already cut; land a `fix:`
  commit with the correction and let it release the next patch. Check
  PyPI, not the tag, before setting `patched_versions`.
- Merge day: push the `fix:` commit itself (fast-forward fallback) so it
  cuts the release; watch the `publish_to_pypi` job before GATE 3.
