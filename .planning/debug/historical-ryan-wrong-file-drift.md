---
slug: historical-ryan-wrong-file-drift
status: resolved
trigger: "Customer (Eric Villa, CATOM-WKS01) submitted a support ticket 2026-07-27: 'When the report is finished it has all my customers not just Ryan.'"
created: 2026-08-09
updated: 2026-08-09
---

## Symptoms

- **Expected:** each run's output (`generated-ryan-report-latest-new-only.csv`, `append-ryan-report-latest.csv`) contains only new "Ryan, Inc." orders since the last run.
- **Actual:** output ballooned to ~9.5 MB / 9,489,298 bytes (`append-ryan-report-latest.csv`) and 47,787 bytes (`generated-ryan-report-latest-new-only.csv`) -- vs. ~145 KB / ~860 bytes on a normal run -- reading, to the customer, as "all my customers, not just Ryan."

## Evidence (from R2 ticket bundle)

Ticket: `feedback/2026-07-27_210343_CATOM-WKS01_92dbc6.zip`.

- `catom.log.tail`: `[WARN] New RYAN 2026-06-24 142013.xlsx not found -- carry-over appender requires the canonical workbook to exist. Skipping append.`
- `browser_config.redacted.json`: `historical_ryan` = `C:\Users\EricVilla\OneDrive - Catom Trucking\Desktop\Ryan AI Equip\New RYAN 2026-06-24 142013.csv` -- a one-off **downloaded report snapshot**, not the real accumulator. Compare the working 2026-08-06 ticket, where `historical_ryan` correctly points at `C:\Users\EricVilla\Catom Trucking\Catom Trucking Shared - Documents\Catom Trucking Shared Files\2026 RYAN MOVES - Copy.xlsx`.

## Root cause

`historical_ryan` had drifted, on or before 2026-06-24, to a stray downloaded `New RYAN <timestamp>.csv` snapshot (almost certainly picked via the missing-file "Browse for File" dialog at some point) instead of the canonical `2026 RYAN MOVES` accumulator on the shared OneDrive path. Since source CSVs are deleted after every run (`_run`'s cleanup step), that stray file never persists -- so from 06-24 onward:
1. `_append_to_xlsx` silently logged a `[WARN]` and skipped the carry-over append, every run.
2. The same missing path was passed as `--append-to`/`--historical-ryan` to `build_ryan_report.py`, which uses it to dedupe against previously-seen order numbers (`filter_new_orders`). With no history to read, nothing was recognized as "already seen," so every run re-emitted the full set of "Ryan, Inc." orders it could see instead of just the new ones -- explaining the ~60x size blowup. Note: the hard customer filter (`Bill To Name == "Ryan, Inc."` in `build_ryan_report.py:795`) was never bypassed -- this was never literally other bill-to customers, just far more rows than "just today's new ones."

**Client confirmed independently** (per Andrew, 2026-08-09): he recognized he had selected the wrong report/file. This matches the evidence exactly.

## Fix

Added a blocking confirmation popup, mirroring the existing "missing file" dialog:

- `app/main.py`: `_looks_like_canonical_workbook(path)` flags a `historical_ryan` path as suspicious if its filename matches the `New RYAN <date>` download-snapshot pattern, or simply doesn't contain "RYAN MOVES". Wired in right after `historical` is resolved in the build flow (`_run`, mode `all`/`build`): if the file exists but fails this check, `_request_wrong_file_confirmation()` blocks the pipeline thread and shows a popup ("This Doesn't Look Like Your Ryan Moves File") with three options -- Browse for the correct file, confirm it's intentional (remembered via `cfg["historical_ryan_confirmed_unusual"]` so it doesn't nag every run), or cancel.
- `app/ui/index.html`: new `#wrong-file-overlay` dialog + `showWrongFile`/`wrongFileBrowse`/`submitWrongFile` JS, same shape as the existing missing-file dialog.
- Regression test: `tests/test_historical_workbook_guard.py` -- 6 cases including the exact stray path from this ticket.

## Verification

- `python3 -m py_compile app/main.py` -- clean.
- `pytest tests/test_historical_workbook_guard.py -v` -- 6/6 passed, including the exact ticket path (`New RYAN 2026-06-24 142013.csv` -> flagged) and the confirmed-good path (`2026 RYAN MOVES - Copy.xlsx` -> not flagged).
- `pytest tests/` -- pre-existing 14 failures in `test_report_editor.py` unchanged (confirmed identical failure set on clean HEAD via `git stash`); no regressions introduced.
- Cannot exercise the actual popup click-path (needs a live pywebview window) -- logic-level only.

## Remaining / blind spots

- By 2026-08-06 the customer's config was already correctly repointed at the shared OneDrive canonical xlsx (likely manually patched), so this exact instance is already resolved on Eric's machine. The code fix guards against the *class* of mistake recurring, not this specific occurrence.
