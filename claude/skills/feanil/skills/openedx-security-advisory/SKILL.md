---
name: openedx-security-advisory
description: The Open edX process for GitHub security advisories on openedx repos, from an unread report to a published advisory - use when someone names a GHSA id to work on, says "triage the advisories", "new advisory from this report", "security fix", "temp fork", "backport the fix", "announce the security patch", "publish the advisory", "GATE 1/2/3" or "triage packet". Fourteen steps with three hard gates (triage packet, fix approach, pre-publish checklist), a triage mode for batches of unread advisories and a fix mode for one at a time, per-repo profiles for install, test, fork and release mechanics. Calls ghsa-advisory-api for the API and fork mechanics and cvss4-scoring for scores.
---

# Open edX security advisories

How the Open edX project takes a security report from `unread` to a
published GitHub security advisory: triage, fix on the advisory's temporary
private fork, external review, backports, a heads-up on Discourse, batch
merge, publish. Written for anyone on the Open edX security response with
advisory access on the affected repo (create the temp fork, edit and
publish the advisory, add collaborators, merge to the release branches).

**The maintainer** below is the person running the process, the user of
this session. They approve every gate, post everything that goes out
under their name, and publish.

## Where things live

Bundled with this skill, in `references/`:

- `workflow.md`: how to investigate a report, repo profiles, fix-delivery
  shapes, linking fix commits, branching and merge timing.
- `cvss-conventions.md`: the openedx scoring conventions (Privileges
  Required role mapping, the XSS account-takeover ceiling, announcing
  severity).
- `advisory-template.md`: the per-advisory tracking file.
- `profile-template.md` and `profiles/<repo>.md`: the **repo profile**,
  where every repo-specific mechanic lives (clone, branch model, fork
  quirks, install, tests, lint, release). Nothing in the process assumes
  openedx-platform.

In the maintainer's **advisory workspace**, a private directory of their
choosing (ask once per session if it is not obvious from the working
directory or a `CLAUDE.md`; never inside a public repo):

- `items/GHSA-xxxx-xxxx-xxxx.md`, one per advisory, from the template. Its
  frontmatter (`stage`, `severity`, `next`, `updated`) is the only state;
  `grep -H '^stage:' items/*.md` is the index.
- `profiles/<repo>.md`: local profiles. A local profile wins over the
  bundled one; a repo with neither gets a local profile at intake.
- `COMPLETED.md`: one closure summary per closed advisory.
- `notes/`: design files and POC payloads.

If the workspace is a git repo, commit the item file after every state
change. Item files hold unpublished vulnerability details and reporter
identities: they never go into a public repo, an issue or a chat that is
not private.

Other skills do the mechanics: `ghsa-advisory-api` for every `gh api` read
or write on an advisory and for the temp-fork git work; `cvss4-scoring` for
any vector or score. If the maintainer has a writing-voice skill, use it
for anything posted under their name. Load them when the step reaches
them, not from memory. A private skill or workspace `CLAUDE.md` that
layers local conventions over this one (state tooling, worktree helper,
voice, privacy check) wins where the two differ.

The flow has three **🛑 hard gates** where you stop, present what you
have, and wait for explicit approval: the **triage packet**, the **fix
approach**, and the **pre-publish checklist**. Publishing itself is always
confirmed separately because it is irreversible.

## Two modes

**Triage mode**, when more than one advisory is `unread`: one subagent per
advisory, each doing steps 1–4 and writing only its item file. Subagents
never post to an advisory, never push, and **never record gate state**:
`stage` stays `triaging` with a `Proposed verdict:` line until the
maintainer approves it in fix mode. Every subagent prompt starts with the
preamble at the end of this file.

**Fix mode**: list the advisories at `triaging` with a proposed verdict,
one line each (`GHSA id | title | proposed verdict | reporter severity`),
and let the maintainer pick one. The pick is worked through steps 5–14.
Each advisory gets its own session, started with its GHSA id, and the item
file is the only hand-off; related advisories (same cluster, same sink) may
share a session. A session that finishes one advisory ends by naming the
next candidate, not by starting it.

## Steps

1. **Intake.** Check the advisory's GitHub `state` and read its comments.
   If it is already `closed` or `withdrawn`, the reason in the comments
   supersedes local state: set `stage: closed`, `status: done`, add the
   `COMPLETED.md` entry, stop. Otherwise:
   - **Duplicate check** before tracing: the repo's open and closed
     advisories (`gh api repos/<owner>/<repo>/security-advisories
     --paginate`) and `COMPLETED.md`, for the same component, route or
     sink. Record `Related:` (`none` or the ids).
   - Read the body and the reporter's POC. Create or fill the item file
     from the template; `stage: triaging`.
   - **Create the temp private fork now** if the report looks real
     (`workflow.md`, Branching & PR Strategy). Fresh forks reject pushes
     for a while, so creating it at intake means it is ready by the time
     there is a commit. Record fork name, default branch and remote name.
   - A repo with no profile gets `profiles/<repo>.md` in the workspace,
     from `profile-template.md`, filled from the repo's `Makefile`,
     `tox.ini`, `.github/workflows/` and `pyproject.toml`, unknowns
     marked `TBD`.

   **Intake from an email** (a report sent to the security@openedx.org
   list instead of filed on GitHub). No advisory exists yet, so file one
   first, then run the rest of intake on it:
   - Duplicate check as above, before creating anything.
   - Confirm the reporter's GitHub login resolves (`gh api users/<login>`)
     when the email gives one; no login means no credit until they supply
     one (ask by reply; the maintainer sends).
   - Create the draft through `ghsa-advisory-api` ("Creating a draft"):
     `summary` is a one-line title in our words (route plus impact, no
     reporter wording); `description` is one source line (reporter name
     and login, "filed from the security@ email", the list archive link)
     then `---` then the email **verbatim**, sign-off included; `cwe_ids`
     the best fit; `severity` a placeholder band (`medium` unless the
     report makes another obvious), replaced by a vector at GATE 1;
     `vulnerabilities[]` from the repo profile with range `TBD`; `credits`
     with the reporter login as `reporter` (accepted on create).
   - Read it back, then the fork and the item file as above. The item's
     GitHub line says the state is `draft`, filed from the security@
     email on the date, and the archive link goes on its own `Email:`
     line.
   - A side note in the email about a different module or root cause gets
     an Open questions entry, not a second advisory, until the sibling
     sweep in step 2 says whether it holds up.
   - **Acknowledge** each new report email with the working group's form
     reply, including a new report folded into an existing advisory as a
     duplicate. A follow-up in a thread already under way gets a personal
     reply instead, which the maintainer writes. The maintainer sends
     either from the list, one email at a time: open the list archive
     link, wait for "sent", then the next.

     ```
     Thank you for your email. We will investigate.

     Best,
     The Open edX Security Working Group
     ```

2. **Trace execution path, sibling sweep.** Start from the real entry
   point (REST endpoint, view, signal, task) and follow code to the
   vulnerable line. Confirm the runtime-invoked class or function matches
   the reported one; capture discrepancies in Notes. Then grep for the same
   permission class, decorator, template filter, handler pattern or helper
   across the repo. Same root cause and same fix: fold in as extra scope.
   Different root cause: a new draft advisory, linked from both files.

3. **Affected versions.** `git log --all -- path/to/file` for when the
   code arrived, then the earliest named release (or package version)
   containing it, using the profile's branch model and pin table. Fill in
   Affected branches and propose the **backport scope** (the profile's
   default unless the bug warrants more).

4. **Reproduce.** Default is a throwaway Django test-client test in a
   worktree, deleted before anything is committed; it seeds the regression
   test. Live reproduction runs against a local Tutor instance, not a
   source `runserver`. Before any pytest run that touches the modulestore
   or forum, **check the backend services are reachable** (Mongo, MySQL;
   one connect attempt each). If they are not up, stop and ask; never
   start a test run blind. Record `Reproduced:` or `Verified by reading:`;
   they are different claims.

5. **🛑 GATE 1, triage packet.** One presentation, nothing posted until
   approved:
   - verdict: `real` / `duplicate` / `false-positive` / `needs-more-info`;
   - the analysis (bug summary, entry point, runtime path, exploitability
     constraints, impact ceiling);
   - CVSS 4.0 table with **full metric and value names**, the computed
     score, and the neighbouring values for any metric in doubt
     (`cvss4-scoring`, then `cvss-conventions.md`; check what the reporter
     already filed first);
   - proposed backport scope;
   - affected-version range, CWE id(s), credits to add;
   - a Links line with the advisory and, when the report came by email,
     the security@ list archive link to the reporter's original message,
     so the maintainer reads the reporter's own words, not only the
     summary.
   Code is cited as **GitHub permalinks pinned to a commit SHA**, not local
   `path:line`. On approval:
   - `real`: PATCH the vector (standalone), then CWE ids,
     `vulnerabilities[]` (ecosystem `pip`, package name,
     `vulnerable_version_range`, `patched_versions` empty), credits, and
     the `## Analysis` appended below a `---` with the reporter's text
     intact, all through `ghsa-advisory-api`. Move the advisory `triage`
     → `draft` if needed. Save the approved writeup as `## Analysis` in
     the item file; set `severity:`. If the reporter asked for a CVE,
     request it now.
   - `duplicate` / `false-positive`: the packet is the closure comment.
     Known community reporters get two or three conversational sentences;
     unknown or first-time external reporters get the longer, formal
     form. Save it as `## Refutation`, hand the text to the maintainer to
     post, close the advisory, `stage: closed`, `status: done`,
     `COMPLETED.md` entry. No CVSS.
   - `needs-more-info`: questions in Open questions; `status: waiting`.

6. **🛑 GATE 2, fix approach.** For a local code change: one paragraph,
   the vulnerability, the fix, one alternative considered and rejected,
   the regression test. **For anything that is not a local code change**
   (new origin, new auth mechanism, cross-repo change, breaking operator
   config): `notes/GHSA-xxxx-xxxx-xxxx-design.md` with 2–4 options, each
   with a one-paragraph mechanism, what breaks, and backport feasibility;
   present that instead. During design work any choice that changes the
   shape of the fix is presented as problem plus options, never decided
   silently; chat is for questions about the options, new options go into
   the file. `stage: fix-design` while this is open.
   **Approval of the approach also authorizes the whole implement-and-push
   sequence** in step 7. Stop and ask only for something unexpected: a
   sibling, an existing test that needs changing, a conflict with the
   approved approach, a caller the approach would break.

7. **Implement, check, push.** A git worktree per advisory off a shared
   clone, with its own virtualenv (`workflow.md`, Parallel work), on the
   branch `<login>/fix-<short-description>`, with the fork as a remote
   named `ghsa-xxxx-xxxx-xxxx`. Then:
   a. Make the change; add a regression test that fails on the unpatched
      code and passes after. `stage: fix-in-progress`.
   b. Run the targeted tests plus the linters per the profile. CI does
      not run on the temp private fork, so these catch what CI would.
   c. Squash to one commit (unless there are genuinely separate logical
      changes), push to the fork, open the **draft PR** with the template
      below, set the advisory's `patched_versions` to `master` (or the
      profile's equivalent). `stage: PR-open`.
   d. **Then** the wider suites (neighbouring apps, anything importing the
      changed module) and a **dry-run cherry-pick onto each backport
      target**. Results and conflicts go in the item file; do not hold the
      push for them.
   e. Report back: PR URL, test and lint results, dry-run conflicts.
   PR body (same for backports, plus a `Backport of <fork PR URL>` line;
   no background, no alternatives, no file lists):
   ```
   Fixes <GHSA id> (private advisory).

   <one sentence: what was wrong>
   <one sentence: what changed>
   <one sentence: regression test added>
   ```

8. **Review.** PR state is read from GitHub, not from chat:
   - `PR-open`: draft, the maintainer has not looked.
   - `ready-for-review`: the maintainer reviewed it and un-drafted it; an
     external reviewer is still needed. **Find one through the volunteer
     fix-reviewer group** in the private security Slack channel (how the
     group works:
     https://discuss.openedx.org/t/seeking-volunteers-to-review-security-fixes/20075).
     Draft a short ask for the channel; the maintainer posts it. The ask
     carries the fork PR
     link, the size of the change, two or three sentences on the bug and
     the fix, and the one or two things worth a close look; no reporter
     names and no landing date (it lands when the review is done). When
     someone takes it, add their
     login as a collaborator on the advisory (that is what gives them the
     fork; `ghsa-advisory-api`, "Collaborators"), note them and the date
     in the item file, and check back if nobody has replied in a day.
     Reviewers are credited on the advisory as `remediation_reviewer` at
     GATE 3.
   - `approved`: `gh pr view --json reviews` shows an `APPROVED` review by
     a login **other than the maintainer's**. Only this triggers
     backports.
   Review feedback is applied as fixups and autosquashed, with the
   maintainer's go-ahead for the force-push.

9. **Backport.** Triggered by `approved`, using the GATE 1 scope; no
   further ask. Cherry-pick onto each target on its own backport branch
   (`<login>/fix-<short-description>-<release>`, its own worktree and
   virtualenv), run the targeted tests and lint there, open one draft PR
   per target on the temp fork, widen `patched_versions` to the range
   form (`>= ulmo`). `stage: backports-open`. If the main fix changes
   afterwards, **re-cherry-pick** rather than patching backport branches
   in place. Package repos release a line instead: `workflow.md`,
   Fix-Delivery Shapes.

10. **Announce the upcoming fix on Discourse.** Claude drafts, the
    maintainer posts. Once the master PR is approved and the backport PRs
    are open, before the batch merge, a heads-up a few days ahead. Target
    date is **the next Tuesday** at 10:00 America/New_York unless the
    maintainer sets another; schedule steps 11–12 for then. The post names
    the affected releases (the backport targets plus `master`), the number
    of defects, and the severity **word** for the CVSS band (low /
    moderate / high / critical; a CVSS 4.0 "Medium" is announced as
    "moderate"), and links the advisory. It does **not** name the
    component or describe the exploit. Present it as raw markdown in a
    fenced block, with the repo and each release name bold, a Discourse
    date object and markdown links:
    ```markdown
    A security patch for **openedx/openedx-platform** will be added to the **<Release A>** and **<Release B>** releases and to the current github master branch around [date=<YYYY-MM-DD> time=10:00:00 timezone=America/New_York].

    It will fix one security defect with a "<severity>" [CVSS 4.0 severity rating](https://nvd.nist.gov/vuln-metrics/cvss).

    Details will be published here after release: [GitHub security advisory](https://github.com/openedx/openedx-platform/security/advisories/<GHSA-ID>)
    ```

11. **Pre-merge refresh, then batch merge.** On merge day, before anything
    lands: fast-forward the fork's base branches to the public branches,
    rebase each PR branch onto its refreshed base, re-run the targeted
    tests, report the new SHAs (fork PRs go stale; one was 131 commits
    behind by merge day). Then the maintainer merges every PR for the
    advisory in one batch, **before** the advisory is published. The
    fork's merge button is the default; when it is broken (a recurring
    GitHub bug) the fallback is a direct fast-forward push of the reviewed
    commits to the public branches, with the exact commands prepared per
    branch. Both recipes are in `ghsa-advisory-api` ("Working in the fork
    from a clone", "When the merge button is broken"). Fork-button merges
    land as single-parent "Merge commit from fork" squashes. `stage:
    merged`.

12. **🛑 GATE 3, pre-publish checklist, then publish.** Resolve the real
    public SHA on `master` and on each release branch (fork SHAs are not
    the public ones). Present, as four lines:
    - fix SHA per public branch, each verified with
      `git merge-base --is-ancestor <sha> origin/<branch>`;
    - the `### Patches` section text and the final `patched_versions`
      range, both already PATCHed and read back from the advisory
      (`ghsa-advisory-api`, "Linking fix commits"; openedx specifics in
      `workflow.md`, Linking Fix Commits);
    - credits added (`.credits_detailed[]`, reviewers included) and CVE
      requested if the reporter asked;
    - **"publish now?"**: publication is irreversible and public.
    CI results are not on the list; the maintainer checks those on the
    PRs.

13. **Close-out.** After publish: `stage: closed`, `status: done`, the
    `COMPLETED.md` entry with the closure summary; the item file stays.
    Remove the fork remote, the worktrees (after the maintainer's
    go-ahead) and any throwaway tests.

14. **Reply on the Discourse announcement.** Claude drafts, the maintainer
    posts, as a reply on the step 10 thread, right after publication. One
    or two sentences: which branches carry the patch, that the advisory is
    public, and that the patch commits are at the bottom of the advisory.
    Add the released version per line for a package repo, the per-branch
    SHAs when the fast-forward fallback was used, and a workaround flag if
    the fix ships one. No apology unless the date slipped, and then one
    clause. Earlier replies, for the register:
    https://discuss.openedx.org/t/20020 (batch, fork fallback), /t/19164
    (per-branch SHAs), /t/19596 (flag).

## Standing rules

- **Pacing.** When the next step is not obvious (several candidate code
  paths, no clear entry point, tangled history), check in within about 15
  minutes with a stated plan and a continue, or a request for redirection.
  Do not burn time silently.
- **Stay on the advisory in hand.** "What's next?" means the next step for
  this advisory. Other advisories' next steps only when asked.
- **Echo before mutate.** Any command that PATCHes, closes or publishes an
  advisory first GETs it and prints `ghsa_id | summary | repo | state` on
  one line, then runs the write. Reading the echo is the check.
- **Fork push retries.** If a push to a fork fails with a remote read error
  or `commit_refs`, wait 10 minutes once and retry once. If it fails again,
  report and stop. No tight retry loops.
- **Never push a security fix to a public repo before disclosure.** All
  fix work happens on the temp private fork; the only pushes to public
  branches are the batch merge in step 11 and, for package fixes, the
  consumer pin bumps after release.
- **Platform pin bumps are direct pushes, never PRs.** After a package
  release, bump the pin on each consuming openedx-platform branch the way
  a private platform fix lands: one `fix: upgrade <package> to X.Y.Z`
  commit per branch, the platform test modules that import the package
  run locally in that branch's own virtualenv, then a plain fast-forward
  push to the branch head (`workflow.md`, Fix-Delivery Shapes, step 5).
- **Public PRs rely on CI.** For follow-up fixes on the public repo after
  disclosure, push first, let CI run, fix what fails. Local test runs are
  for the private fork, scoped to the targeted suites plus the linters.
- **Secrets never go through chat.** The maintainer runs an upload or auth
  step themselves (the `!` prefix in Claude Code) with the token in an
  environment variable; if a secret is needed, ask for it to be placed in
  a named variable.
- **Nothing unpublished leaves the advisory.** Unpublished advisory
  content, reporter identities and fork names stay in the advisory, its
  fork and the private workspace. Outward text (PR bodies, reporter
  comments, the Discourse post, the reviewer ask) is read once for them
  before it is handed over.

## Subagent preamble

Paste at the top of every advisory subagent prompt (triage mode, repro,
verification):

```
You are triaging <GHSA id> for the <repo> repo in worktree <path>, following
steps 1–4 of the openedx-security-advisory skill. Write findings only to
items/<GHSA id>.md, created from the skill's references/advisory-template.md
(sections: Reporter's claim, Notes, Affected branches, Proposed verdict, Draft
analysis, Proposed CVSS, Related, Log). Rules: do not post, PATCH, push, or
edit source; do not mark any gate as approved or set stage beyond `triaging`;
cite code as GitHub permalinks pinned to the commit SHA you read; spell out
CVSS metric and value names in full (e.g. "Attack Vector (AV): Network (N)");
check backend services before any pytest run and stop if they are down. End
your report with the proposed verdict and a list of open questions for the
user.
```

## Stages

`unread` → `triaging` → `fix-design` → `fix-in-progress` → `PR-open` →
`ready-for-review` → `approved` → `backports-open` → `merged` → `closed`.
`duplicate` and `false-positive` go straight to `closed`. `merged` means
landed publicly but not yet published.
