# Acceptance protocol

| Test | Procedure and evidence | Coverage at PA2 |
| --- | --- | --- |
| AT-01 | Sign in as management, log out and request / and /export/ directly. Both redirect to login. | test_auth |
| AT-02 | Create a goal and a new count KPI, verify five rows, rename and confirm draft deletion. Try to remove ED-1.1.1 and expect 409. | test_create, test_preserve |
| AT-03 | Save 20 for ED-1.1.1 in 2026, compare the 2027 target with 3, clear 2026 and restore 7. Attempt with unit and expect 403. | test_write plus manual year/clear check pending |
| AT-04 | Submit 0 then 1.25 for a count. Keep zero on rejection. Submit 110 for ED-1.1.2 and try to edit a research result as unit. | test_write |
| AT-05 | Open ED-1.1.2 for 2026. Verify 1.8% against 2% gives −0.2 pp. Save a result, inspect author and time, then compare CS-4.3.3 with no gap. | test_status, test_write, test_milestone plus visual check pending |
| AT-06 | Compare query results with export and overview for Research 2026, Academic 2027 and Campus 2030. Check code order, values, status and counts. Compare the register as well. | test_report plus manual register check pending |
| AT-07 | Use /admin/ to move unit from Academic affairs to Campus services. Sign in again. Open CS-4.3.3, check that ED-1.1.1 is hidden, then restore the profile. | test_scope and test_milestone cover parts. Admin form walkthrough pending |
| AT-08 | Choose Research office in 2026, change language twice, compare filters, counts and codes. | test_language covers one switch. Round trip pending |
| AT-09 | Replay first twelve test_write scenarios. Four saves redirect. Six forbidden role writes return 403. Two cross-unit requests return 404. Check storage and unit CSV. | test_write and test_scope |
| AT-10 | Attempt a duplicate row and compare fixed status vectors. Save 9 for ED-1.1.1, restart with the same file and verify 9. | test_unique, test_status and restart evidence in results |
| AT-11 | Replay the load profile in verification.md per endpoint. Record all response times and errors. | Planned W8 |
| AT-12 | Run the three baseline tasks with five consenting participants and record unaided correct first attempts. | Planned W9, subject to participation |

## Baseline and measurements

Freeze the 2026 seed extract before measurement. Use the same laptop, browser, records and instructions for both workflows. In a spreadsheet and in the app, locate ED-1.1.1, change its actual from 8 to 9, then summarise Academic affairs. The unit has eight rows, seven reported and one missing. Restore the starting copy before each run.

Plan five consenting participants, alternating the starting tool. Time three repetitions per task from instruction to correct result. Count first-attempt success without help in the app. Record errors, assistance and incomplete attempts separately. Compare correct median summary times with 100 × (sheet − app) / sheet. A 20% reduction is a target.

For each of overview, register and CSV, use 500 annual rows across five years, ten signed-in readers and local PostgreSQL. Warm up once per reader, then time 30 requests each. Sort 300 times per endpoint and inspect rank 285. Require ≤3 s and zero errors. Record hardware, build and dataset.

Use baseline-2026.csv and tests/baseline_tasks.csv. First use a clean seed without any edits. Use a management login for lookup and summary, and unit for entry. Prepare the correct role before starting each timer. Stop unsuccessful attempts after 180 seconds. Log anonymous participant number, tool, order, repetitions, correctness, elapsed seconds and errors locally. No participant data in Git. The load set is a separate planned fixture of 100 artificial KPIs with five rows each.

Run python -m pytest -q from the repository root. The pre-defense cases in tests/test_cases.csv remain a separate plan. All mandatory tests must pass before release. Reproduce failures, record expected and actual values, fix the issue and rerun the suite.
