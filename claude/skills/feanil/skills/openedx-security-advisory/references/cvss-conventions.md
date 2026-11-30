# CVSS conventions for openedx

The CVSS 4.0 cheat sheet, the scoring script and the worked examples are
the `cvss4-scoring` skill. This file holds only what is specific to
openedx, so initial proposals are consistent from one advisory to the
next. The maintainer is the final arbiter.

The initial score is part of the **GATE 1 triage packet**: present the
vector with full metric and value names, one line of reasoning per metric,
the neighbouring scores for any metric in doubt, and what the reporter
filed, then wait for approval before writing it to the advisory (a
standalone vector PATCH, see the `ghsa-advisory-api` skill).

## Privileges Required (PR): openedx role mapping

The convention for **initial** scoring; advisory notes can flag
deployment-specific deviations.

- **PR:N**: unauthenticated **or** any path reachable by a self-registered
  learner. Student open-registration is assumed to be the upstream
  default, so a bug that only needs a student login still scores `PR:N`.
  Mention the assumption in the advisory notes.
- **PR:L**: requires **course-staff** or another instructor-level role
  scoped to a course or org. Routine privilege held by many users on a
  typical instance.
- **PR:H**: requires **global staff** (`is_staff`), `is_superuser`, or a
  Django admin / `manage.py`-level capability.

## XSS on the LMS or Studio origin

Scored at the **account-takeover ceiling**
(`VC:H/VI:H/VA:H/SC:H/SI:H/SA:H`), as on
GHSA-hh7c-hrv9-6qw9 and GHSA-2vm4-4f35-jgpv
(https://github.com/openedx/openedx-platform/security/advisories/GHSA-hh7c-hrv9-6qw9,
https://github.com/openedx/openedx-platform/security/advisories/GHSA-2vm4-4f35-jgpv).
The session cookie is HttpOnly, but the script can read the CSRF token and
call any API as the victim, including changing the account email and
resetting the password; on Studio it can inject and publish course
content; the worst-case victim is global staff or a superuser. Score lower
only when the execution context is genuinely isolated: a sandboxed origin
with no session, as after the CSP-sandbox fix in GHSA-c6xg-fh3c-vvhh
(https://github.com/openedx/openedx-platform/security/advisories/GHSA-c6xg-fh3c-vvhh).
PR follows who can plant the payload under the role mapping above; UI is
`P` when the victim merely views the page and `A` when they must open a
specific link (a certificate URL, for instance).

## Announcing severity

The Discourse heads-up (skill step 10) uses the severity **word**: low,
moderate, high, critical. A CVSS 4.0 "Medium" is announced as "moderate".
