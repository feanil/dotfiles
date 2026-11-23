# Misses

Changes a human found that a run of `collect.py` did not flag, or flagged
under the wrong signal. One line each: PR, what it changed, why the
signals missed it. Fix `signals()` after adding a line.

- 2026-11-23, Willow: backport PRs into `release/verawood` and
  `release/ulmo` (e.g. #38490, #38870, #39122, #38716) were counted as new.
  The search had no base filter. Fixed: `base:<default branch>`.
- 2026-11-23, Willow: fast-track DEPR tickets (#38757, #38959, #39358,
  #565) showed empty Removal/Replacement. The fast-track form uses
  Description and Task List. Fixed in `parse_form` callers.
- 2026-11-23, Willow: the wiki matched #39382 and #39310, which have not
  merged. Not a signal bug; SKILL.md now says to confirm wiki PRs merged.
