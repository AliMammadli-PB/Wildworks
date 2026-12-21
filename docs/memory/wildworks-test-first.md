---
name: wildworks-test-first
description: Wildworks: iterate locally on Linux, user tests by hand; release to Windows/site only when asked
metadata:
  type: feedback
---

On 2026-12-20 the user said (Azerbaijani): put a test build on the Desktop, they will test by hand on Linux; keep coding and testing manually for now, and release to Windows once at the end.

**Why:** each site release (Linux package + Windows build under Wine) takes a long time and they want to try changes immediately.

**How to apply:** after changes, compile the editor target and tell them to start `~/Desktop/Wildworks-Test.sh` (runs the project with `-game`, always the latest compiled code). Do not run `Tools/release.sh` unless they ask for a release. See [[wildworks-site]].

2026-12-20: the user said "özüm test edəcəm, sən test etmə" after my windowed test runs kept popping up on their screen and catching their clicks. **How to apply:** build and run non-visual checks only (compile, check_text.py); do not launch the game or editor window for screenshots unless they ask. Tell them what to try and with which command.
