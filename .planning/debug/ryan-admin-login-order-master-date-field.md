---
slug: ryan-admin-login-order-master-date-field
status: resolved (code hardened; full fix needs one manual Axon step)
trigger: "Customer (Eric Villa, CATOM-WKS01) submitted a support ticket 2026-08-06: 'Under the new Ryan admin log in for Axon when I run the report, it says failed, no visible data.'"
created: 2026-08-09
updated: 2026-08-09
---

## Symptoms

- **Expected:** Order Master Report step downloads both presets (Summary Per Order + Detail) same as it does under Eric's login.
- **Actual:** Under the newly-added `Ryan` Axon login, the step fails 9 seconds in: `[ERROR] Failed to download order_master: Could not set report end date: No visible date input found`. `new_ryan` and `audit_info` still succeed; `order_master` preflight then fails ("Order Master Report*.csv" never produced).
- **Not reproducible under `Eric`:** the same machine, same day, ran the full pipeline twice successfully under `username='Eric'` (08:42 and 08:58 runs) before the `Ryan`-login run failed at 09:47.

## Evidence (from R2 ticket bundle)

Ticket: `feedback/2026-08-06_144959_CATOM-WKS01_61162a.zip` (pulled via `tools/catom-tickets.py get latest`).

`catom.log.tail`:
```
[09:47:54] [LOGIN] username from config='Ryan'
[09:48:05] [INFO] Logged in to Axon
[09:48:33] [OK] Downloaded new_ryan: New RYAN 2026-08-06 094830.csv
[09:48:33] [INFO] Downloading order_master...
[09:48:42] [ERROR] Failed to download order_master: Could not set report end date: No visible date input found
```
vs. the same day, earlier, under Eric:
```
[08:42:38] [LOGIN] username from config='Eric'
...
[08:43:38] [OK] Downloaded order_master: Order Master Report 2026-08-06 084329.csv
[08:43:38] [OK] Downloaded order_master: Order Master Report 2026-08-06 084338.csv
```

## Root cause -- two contributing factors

1. **Code robustness gap (fixed here):** `execution/download_reports.py::_set_end_date_today()` did a single, one-shot DOM scan for the date input with no retry. Its sibling `_select_report_format()` already retries up to 5x with waits specifically because Axon's Sencha UI renders inconsistently. The date-field lookup never got the same treatment, so any slow render under an account whose Order Master screen takes longer to paint hard-fails instead of waiting it out.
2. **Operational gap (the actual trigger, per Andrew):** `Ryan` is a newly-provisioned admin login. Axon's report *presets/format layout* are saved per-user-profile -- the "Order Master Report" template Eric's account has saved was never saved under Ryan's profile. A fresh admin account landing on the report screen without that saved template renders a different/incomplete layout, which is consistent with the date field not being where the code expects it 9 seconds in. This is the primary fix: **the Order Master Report needs to be opened once under the Ryan login and saved to that profile**, same as it already is under Eric's. Once Ryan's profile has the report saved as an option, the report screen should render identically to Eric's and the existing automation should just work.

## Fix

- **Code (this session):** `_set_end_date_today` now retries up to 6x (1s apart) before failing, matching `_select_report_format`'s pattern, so a slow-rendering report screen no longer hard-fails on the first snapshot. On exhausted retries it also dumps the visible `<input>` DOM to `date_field_debug.txt` (same convention as `preset_debug.txt`) so any repeat failure gives real evidence instead of another blind ticket round-trip.
- **Operational (needs Eric/Ryan, not code):** Open Axon under the `Ryan` login, navigate to Order Master Report, and save/pin it to that profile the same way it's saved under Eric's. This is the actual root-cause fix -- the code hardening is a safety net for slow renders, not a substitute for the report existing on the new profile.

## Verification

- `python3 -m py_compile execution/download_reports.py` -- clean.
- Cannot reproduce live against Axon under the `Ryan` login from this environment (no Windows box, no Axon credentials here). Retry logic + diagnostic dump are unverified against the real failure until Eric/Ryan run v2.0.16 (or later) with the report saved to Ryan's profile.

## Remaining / blind spots

- Whether the retry alone (without saving the report to Ryan's profile) would have been sufficient is unknown -- if Ryan's profile genuinely renders a different report layout rather than just a slower one, retrying won't help and `date_field_debug.txt` will be the next diagnostic step.
