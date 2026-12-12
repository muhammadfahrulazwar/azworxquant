# Baseline regression floor (Task 1)

Recorded 2026-12-09 (UTC) on branch `codex/application-completion` at commit `0286112`, with only the Hypothesis lock change applied (no product code changed).

## Result

| Metric | Count |
|---|---|
| Tests run | 373 |
| Passed | 359 |
| Skipped | 14 |
| Failures | 0 |
| Errors | 0 |
| Unexpected successes | 0 |

Runner exit code 0, `Ran 373 tests in 448.957s`, `OK (skipped=14)`. This matches the PR #9 reference (359 passed, 14 skipped). Requirement 20.1 floor: **at least 359 passed, 0 failures, 0 errors**.

## Command and environment

```powershell
$env:AQ_MODE='paper'; $env:AQ_REQUIRE_TERMINAL='1'; $env:AQ_REQUIRE_ANALYTICS='1'
$env:AQ_REQUIRE_INTELLIGENCE='1'; $env:AQ_REQUIRE_CANDIDATES='1'; $env:AQ_REQUIRE_BROWSER='1'
$env:POLARS_MAX_THREADS='2'; $env:AQ_PLAYWRIGHT_CHANNEL='msedge'
$env:AQ_LIGHTWEIGHT_BUNDLE="$env:LOCALAPPDATA\AzworxQuant\m14_session\lwc\lightweight-charts.standalone.production.js"
$env:AQ_LIGHTWEIGHT_LICENSE="$env:LOCALAPPDATA\AzworxQuant\m14_session\lwc\LICENSE"
.venv\Scripts\python.exe -m tools.run_ci_tests
```

- Windows, CPython 3.13.17 (`.venv`, uv-managed), Microsoft Edge via Playwright 1.65.3.
- Lightweight Charts 5.3.0 bundle SHA-256 `338a625e…6142e9` and LICENSE SHA-256 `70c9d538…ef823`, both equal to the CI-pinned digests.

## Skipped tests (all environment-only, same set as CI)

- `test_v6_mission01.EngineTests` (5): isolated NautilusTrader candidate not installed.
- `test_v6_mission03.Rc10Tests` (3), `test_v6_mission04.HistoricalTests.test_split_sensitivity_and_replay`, `test_v6_mission07.PrecisionTests.test_six_decimal_fill_and_native_accounting`: isolated RC10 environment required.
- `test_v6_mission18.TerminalCoreTests.test_readonly_ledger_and_symlink_boundary`: symlink creation unavailable on this Windows account.
- `test_v6_mission22.EvidenceTests.test_future_forecast_resolution_is_rejected_even_if_resealed`: local Chronos evidence artifact unavailable.
- `test_v6_mission24.EconomicEventsTests.test_official_revision_matches_and_restarts`: official workbook capture unavailable.
- `test_v6_research.ResearchReplayTests.test_reopen_deduplicate_and_keep_risk_denial`: optional engine unavailable.

## Hypothesis dependency evidence

Added to `requirements-v6-terminal.txt`, which both the CI `intelligence` and `browser-verification` jobs (and `tools/self_hosted_ci.py` intelligence/browser lanes) install. The `offline-core` and `candidate-fixtures` jobs do not install it, so property tests must skip when `hypothesis` is absent unless a mandatory flag (for example `AQ_REQUIRE_TERMINAL`) is set.

| Package | Version | License | Wheel | SHA-256 |
|---|---|---|---|---|
| hypothesis | 6.155.7 | MPL-2.0 | `hypothesis-6.155.7-py3-none-any.whl` | `9f634bdb1f9e9b8ab6ba09431cf2deedb750c96978125a6fb3c5a0f6c6db4131` |
| sortedcontainers | 2.4.0 | Apache-2.0 | `sortedcontainers-2.4.0-py2.py3-none-any.whl` | `a163dcaede0f1c021485e957a39245190e74249897e2ae4b2aa38595db237ee0` |

- 6.155.7 (published 2026-06-21) is the last Hypothesis release with a pure-Python wheel. From 6.156.1 onward PyPI ships only native per-platform wheels, which would need more hashes and a native-code review.
- Runtime requirements on CPython ≥3.11: `sortedcontainers>=2.1.0,<3` only (`exceptiongroup` applies to Python <3.11).
- Hashes taken from the PyPI JSON API. OSV query for both pins returned no advisories.
- Verification: a disposable `python -m venv` with real pip installed all five CI locks with `--only-binary=:all: --no-deps --require-hashes`; `python -m pip check` reported "No broken requirements found"; `verify_dependencies()` reported "OSV checked 27 pinned dependencies". The workspace `.venv` has no pip, so it was updated with `uv pip install` using the same flags, and `uv pip check` reported all packages compatible.
- `release/ci/reviewed-files.json` still records the previous digest of `requirements-v6-terminal.txt`. It is only used by the Mission 27D public snapshot export, which is marked historical and inactive, so it was left unchanged.

# Task 19 result: full Regression_Suite with the feature work applied

Run 2026-12-10 06:11:08 to 06:22:50 UTC on branch `codex/application-completion` (HEAD `0286112` plus the uncommitted work for tasks 1–18), Windows, CPython 3.13.17 `.venv`, Microsoft Edge through Playwright 1.65.3. Same command and environment as the baseline section above (`AQ_MODE=paper`, `AQ_REQUIRE_TERMINAL/ANALYTICS/INTELLIGENCE/CANDIDATES/BROWSER=1`, `POLARS_MAX_THREADS=2`, `AQ_PLAYWRIGHT_CHANNEL=msedge`, the pinned Lightweight Charts bundle and LICENSE).

| Metric | Baseline `0286112` | Task 19 |
|---|---|---|
| Tests run | 373 | 478 |
| Passed | 359 | 464 |
| Skipped | 14 | 14 |
| Failures | 0 | 0 |
| Errors | 0 | 0 |
| Unexpected successes | 0 | 0 |

Runner exit code 0, `Ran 478 tests in 699.283s`, `OK (skipped=14)`, wall time 702 s. 464 passed is 105 above the 359 floor (Requirement 20.1). The 105 extra tests are the feature's new unit, property and browser tests.

- Skipped tests: the same 14 tests with the same environment-only reasons as the baseline list. No new skip reasons. No browser test skipped, because `AQ_REQUIRE_BROWSER=1` turns a missing browser into a failure.
- Evidence: `.kiro/specs/application-completion/ci-test-outcomes-task19.json` (SHA-256 `b55ebfaa…5a4230ee91`), copied from the runner's output. The untracked root `ci-test-outcomes.json` was backed up before the run and restored afterwards (SHA-256 `48e61681…59367854b5`, the 2026-12-09 12:12 UTC file).
- An earlier attempt was cut off by a console `^C` delivered by the background-process host during `test_v6_application_intelligence`, before any test reported a failure. The runner never wrote outcomes for it. The counted run above ran in the foreground and completed.

## Pre-existing time-dependent test (not a product change)

`tests/test_v6_mission18.py::TerminalBrowserTests.test_real_terminal_navigation_jobs_and_charts` asserted exactly three `CLOSED` labels on Security & Admission. The `native-rc10-publication-age` gate in `tools/mission14_pilot.py` (`native_gate`, lines 43–47) reports PASS once the wall clock reaches `NATIVE_GATE_UTC` (2026-12-10T03:08:15.108030Z), so the assertion started failing on its own date with no code change.

Only the test assertion changed (`tests/test_v6_mission18.py`, the Security & Admission block after `page.get_by_role("link", name="Security & Admission").click()`). It now takes the publication-age state from `tools.mission14_pilot.native_gate()` evaluated in the test process and asserts, row by row in the "Independent admission gates" table: `human-owner-approval` CLOSED, `native-rc10-admission-evidence` CLOSED, publication-age CLOSED before the deadline and PASS after it, exactly three gate rows, a `CLOSED` count equal to the expected number, and the "Historical execution is blocked." notice. Gate evaluation, admission code and the deadline are unchanged (Requirement 19.7). Admission stays closed because 2 of 3 gates remain CLOSED.

A search of `tests/` for other assertions that assume the publication-age gate is CLOSED found none that fail: `test_v6_mission19` already compares against `native_gate()`, `test_v6_mission20` checks only the two always-closed gates, and `test_v6_mission14_pilot`, `test_v6_mission14_admission` and `test_v6_mission14_preflight` pass explicit `now` values.
