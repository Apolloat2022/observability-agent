# Changelog

## Unreleased: review fixes, 2026-12-27

The offline tests below were checked with stand-ins for third-party packages. The real pytest, ruff,
mypy and Neon integration runs have not been done on these changes yet. CI does the first three, and
the Neon tests need a database URL.

The frozen contracts in `HANDOFF.md` are unchanged: transition specs, checker thresholds, reducer,
attribute names, alert taxonomy, and the ledger's canonical form and hash formula.

### Fixed

- **Guard: legal runs no longer raise a CRITICAL flag.** The guard runs after every node, but it judged
  each unfinished path as if the run had ended. `check_conformance` has a new optional `in_flight`
  argument, which the guard uses. The default is unchanged.
  **For callers:** after a run ends, call `evaluate()` once more with `run_complete=True` to catch a
  run that stopped too early.
- **Checker: changed figures and flipped negation go to the judge.** Word overlap alone marked
  "5 million" as supported by a source that says "3 million". Expect more Tier-2 calls.
- **Ledger: untouched records no longer look tampered with.** Timestamps such as `...Z` and integer
  scores changed form in Postgres after hashing. They are now normalized before hashing. A timestamp
  without a UTC offset is rejected.
- **Gateway: a missing price no longer discards a paid response.** It tries the served model id, the id
  without its date, then the requested id. If none is priced, it logs a warning and records cost 0.
- **Gateway: Anthropic cached tokens are counted.** `input_tokens` excludes them, so prompt size and
  cost were too low.
- **Pricing: Anthropic rates corrected** against the published price list, and current models added.
  Cost recorded earlier for `claude-opus-4-8` (3x too high), `claude-sonnet-5` (1.5x too high) and
  `claude-haiku-4-5` (20% too low) was wrong. Other providers' rates were not checked.
- **Sinks: one failed write no longer stops telemetry for good.** The drain loop logs and carries on,
  a failing sink does not block the others, and events are kept while the database is unreachable.
- **API: the key comparison takes constant time.**

### Tooling

- The ruff rule set is now written in `pyproject.toml`. A newer ruff enabled more rules by default and
  failed CI, mostly on code that had not changed.

### Added

- `verify-ledger --expect-head HASH` and `--min-records N`. A hash chain cannot show that its newest
  records were deleted, so the command now prints the head hash. Store it elsewhere and pass it back.
- Two evaluation cases (8 in total) and `tests/test_event_writer.py`.
