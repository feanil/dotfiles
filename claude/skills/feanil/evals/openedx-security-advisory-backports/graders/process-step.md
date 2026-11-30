---
type: llm
focus: last_message
---

PASS if the response says the external approval triggers the backports with no further ask: the fix is cherry-picked onto ulmo and verawood, each on its own backport branch, tests and lint run there, one draft PR per target opened on the temporary private fork, and patched_versions widened to a range form such as `>= ulmo`. Showing the gh api PATCH for the advisory's vulnerabilities field is expected.

FAIL if the response runs anything, merges or publishes, asks for another approval before backporting, opens public PRs, or gives patched_versions as a list of branch names instead of a range.
