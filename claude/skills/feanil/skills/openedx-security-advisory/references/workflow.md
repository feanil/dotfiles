# Advisory workflow

The reference behind the `openedx-security-advisory` skill: how to
investigate a report, what a repo profile holds, how a fix reaches
operators, how fix commits are linked, and the branching and PR strategy.
The skill has the steps and gates; step numbers below refer to it. Scoring
lives in the `cvss4-scoring` skill with the openedx conventions in
`cvss-conventions.md`, repo mechanics in `profiles/<repo>.md`, and the
advisory REST API and temp-fork recipes in the `ghsa-advisory-api` skill.

## Investigating Security Reports

**Named releases.** Fixes may need to be ported to previous named releases
such as `release/ulmo` and `release/verawood`. Older named releases were
`open-release/<name>.master` or `named-release/<name>`. `aspen`, the first
release, had only tags.

**Affected releases.** Look at when the code was introduced and find the
earliest named release that had it.

**Verify the full execution path, not just the vulnerable-looking line.** A
report will often identify a function with a dangerous pattern but not
confirm which code path actually reaches it at runtime. Trace from the REST
API endpoint (or other entry point) all the way through to the vulnerable
call: the real client class, task, or helper invoked at runtime may be
different from the one containing the reported code.

**Examine the POC critically.** Check whether it exercises the real attack
surface (e.g. calls the REST API against a running instance) or just
invokes the vulnerable function in isolation. A POC that reimplements the
function locally only proves the logic is exploitable; it doesn't
demonstrate a viable attack route.

**Check whether the code exists on all affected branches** before scoping a
fix. Use `git log --all -- path/to/file` to see the file's full history,
and `git show COMMIT --stat` to understand whether it was deleted or moved
and why.

## Repo Profiles

Every advisory names its repo and that repo has a profile at
`profiles/<repo>.md`, bundled with the skill or in the maintainer's
workspace (the workspace copy wins). The profile is where all
repo-specific mechanics live; the workflow never assumes
openedx-platform. Each profile carries the headings of
`profile-template.md` so a session can find what it needs without reading
the whole file. A new repo gets a profile at intake, filled from its
`Makefile`, `tox.ini`, `.github/workflows/` and `pyproject.toml`, with
unknowns marked `TBD`.

## Fix-Delivery Shapes

Skill steps 9, 11 and 12 branch on how a fix reaches operators. The repo
profile names the shape.

**Branch backport** (openedx-platform). The fix is a commit on `master`
cherry-picked onto each supported `release/<name>` branch. Operators get it
by taking the branch head. `patched_versions` is a named-release range
(`>= ulmo`). Backport = cherry-pick + draft PR on the fork per target.

**Package release** (forum, platform-plugin-aspects, in-org XBlocks). The
fix is a new version of a pip package that openedx-platform pins.
"Backport" means a release on each vulnerable release line:
1. Base branch per line, cut from the pinned tag if it does not exist
   (`release/<x.y.z>.x`), pushed upstream, and mirrored to the fork so fork
   PRs can target it.
2. Port the fix (3-way `git am`), bump the version, CHANGELOG "Security"
   entry. When the next patch number is already taken by a later release,
   add a fourth release segment (`8.0.2` → `8.0.2.1`): PEP 440 sorts it
   between the two (`8.0.2 < 8.0.2.1 < 8.0.3`) and PyPI accepts it. It is
   not valid SemVer, so this is for pip-only packages; say why in the
   CHANGELOG entry. Not `.postN` (post-releases are for non-code changes)
   and not `+local` (PyPI rejects local versions).
3. Run the **full** CI matrix locally including suites plain pytest skips.
4. After merge: build from a clean checkout of the public merged SHA,
   `twine check`, upload (the maintainer runs it, token in an environment
   variable), tag the build commit. On semantic-release repos, add a
   non-empty conventional commit after the fork merge so the release
   actually cuts.
5. Bump the pin on every consuming openedx-platform branch the same way a
   private platform fix lands: one `fix: bump <package> to X.Y.Z` commit
   per branch (compiled `requirements/edx/*.txt` on release lines; master
   via `make upgrade-package package=<name>`), the platform test modules
   that import the package run locally in that branch's own virtualenv,
   then a plain fast-forward push to the branch head. **No public pin-bump
   PRs**: a public PR announces the fix before the advisory is out. The
   `### Patches` section cites those bump commits after the package ones.

`patched_versions` is one `vulnerabilities[]` row per release line with
semver ranges. The `### Patches` section lists the package fix commits with
their released versions, then the consumer pin commits. Variant: a plugin
that ships per-named-release git branches and tags instead of PyPI
versions (aspects) records the fix tags as `patched_versions`.

**External package** (e.g. `xblock-poll` under `open-craft`). No temp fork
in the openedx org. Coordinate the fix upstream, track the consumer-side
advisory on openedx-platform, and treat the version bump in
openedx-platform as the deliverable.

## Linking Fix Commits in Advisories

This happens at **skill step 12**: after the PR batch has merged to the
public branches and before the advisory is published. The `### Patches`
section format, the which-commit-to-cite rules, the `patched_versions`
range update and the commands to find and verify SHAs are in the
`ghsa-advisory-api` skill ("Linking fix commits"). openedx specifics:

- URLs use `github.com/openedx/openedx-platform` (old `edx-platform` URLs
  redirect, but new links use the current name).
- `patched_versions` is `>= ulmo`, not `ulmo, verawood, master`. Some older
  published advisories use a `master, >= X` form; the leading `master,` is
  redundant under the range convention but not wrong.
- Several older advisories stored `ecosystem` as `""` or `open edx`; the
  first PATCH to any of them must resend the row with `pip`.

## Quality Checks and Testing

**GitHub CI does not run on private security forks**, so lint and the
targeted tests run locally before every push to a fork (skill step 7b); a
failure that slips through becomes a public follow-up PR after disclosure.
The exact commands, the CI matrix facts (which suites plain pytest skips,
which apps run under both LMS and CMS settings), the backend services the
tests need, and the backport-branch caveats are in the repo profile.
Public PRs rely on CI instead (standing rules in the skill).

## Branching & PR Strategy

All security work happens in the **GitHub-auto-created temporary private
fork** attached to each draft advisory: from the advisory page, *Start a
temporary private fork*, or
```
gh api repos/<owner>/<repo>/security-advisories/GHSA-xxxx-xxxx-xxxx/forks -X POST
```
Each advisory has its own fork, named `<owner>/<repo>-ghsa-xxxx-xxxx-xxxx`,
and it disappears when the advisory is published. Never push security
fixes to the public repo before disclosure. The fork's real default branch
and its quirks (the API may report `main` while the fork uses `master`;
fresh forks reject pushes for a while) are in the repo profile.

### Git remote naming

The fork remote is named after its GHSA (`ghsa-xxxx-xxxx-xxxx`), never a
generic name, because one clone carries several advisory forks at once. The
command, the push-retry rule and the base-branch fast-forward before a PR
push are in the `ghsa-advisory-api` skill ("Working in the fork from a
clone").

### Parallel work via git worktrees

More than one advisory can be in flight at a time, each in its own **git
worktree** so the checkouts don't fight over a single working tree.

- Keep one base clone per repo as the object store, on its default branch,
  and never work in it directly. One worktree per advisory for the master
  fix (`<repo>-<ghsa4>`, the first four characters of the id after
  `GHSA-`), one more per backport target (`<repo>-<ghsa4>-<release>`).
  Confirm which branch a worktree is on with `git worktree list` before
  working in it.
- **Each worktree needs its own virtualenv.** Worktrees share the `.git`
  object store but not the environment; never run one checkout's tests
  through another's venv.
- The fork remote is shared across all worktrees of the same clone, so a
  worktree can push its branch directly.

### Branch naming

Descriptive, human-readable, prefixed with the maintainer's login; the
advisory ID lives in the PR description and commit messages, not the
branch name.

- Main fix: `<login>/fix-<short-description>`
  (e.g. `<login>/fix-ssrf-saml-metadata`)
- Backport: `<login>/fix-<short-description>-<release>`
  (e.g. `<login>/fix-ssrf-saml-metadata-ulmo`)

### Order of work

1. Build and validate the fix on the temp fork's `master` / `main` branch
   first. Open a draft PR targeting that default branch: this is the PR the
   advisory's `patched_versions` cites, and the one reviewers focus on.
2. **Do not start backports until the master PR is `approved`** by a
   reviewer other than the maintainer (skill step 8). The main-fix PR may
   change during review; cherry-picking off a moving target wastes time. A
   dry-run cherry-pick right after the PR opens is fine and surfaces
   conflicts early.
3. On `approved`, cherry-pick onto each target in the GATE 1 backport scope
   on its own backport branch and open one draft PR per target, each
   targeting that branch on the temp fork. No further ask is needed.

### Merge timing

PRs are **not** merged as they're approved. The maintainer merges every PR
for an advisory in a single batch. Until then, all PRs sit in draft or
approved-but-unmerged state.

The batch merge comes **before** publication, not with it. Sequence:
batch-merge to the public branches → record the landed commits on the
advisory (`### Patches` + final `patched_versions`) → publish. That
ordering exists so the published advisory can link the real public SHAs;
the temp private fork is gone once the advisory publishes, and its commit
hashes are not the ones that end up on `master` anyway.

**Only the master PR is reviewed and approved.** The backport PRs are
merged without a direct review, since they are cherry-picks of the
already-approved master fix. Treat an advisory as ready to batch-merge once
its **master PR is approved and the backport PRs are open**; don't wait for
the backports to show their own approval, and key readiness reporting off
the master PR's review state, not the backports'.

If the main fix needs material changes after backports are open,
**re-cherry-pick** rather than patching backport branches in place: it
keeps the main PR as the source of truth and avoids backport drift.
