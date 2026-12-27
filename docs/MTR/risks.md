# MTR risk review

Review date 27 December 2026. The individual project developer owns follow-up. This update keeps the identifiers and pre-mitigation planning estimates in the [PA2 register](../PA2/risks.md). No new costs, probabilities or participant results are inferred from automated tests.

| ID | Risk and current status | Evidence at MTR | Trigger and response |
| --- | --- | --- | --- |
| R1 | Ambiguous strategy notation · open | Software checks cover status calculations. The meaning of a disputed symbol still requires confirmation. | If a target is ambiguous, flag the affected KPI, verify the definition and retest the status. |
| R2 | Disclosure across departments · monitored | Scope checks cover direct record access, exports and notification visibility after reassignment. | If another department's record is visible, stop release, restrict access and repeat the affected tests. |
| R3 | Missing data treated as zero · monitored | Validation and reporting tests cover numeric inputs and empty fields. | If totals disagree, trace nullable values from the database to the report and reconcile before export. |
| R4 | Demo environment fails · reduced, open | Clean migrations and the same test suite succeeded on SQLite and PostgreSQL in the verification workspace. | Rehearse on the presentation laptop. If setup fails, use a separate local SQLite demo with synthetic data. |
| R5 | Paid hosting required · open | The current demonstration runs locally. | Reassess only if remote deployment is required. Check university hosting before committing funds. |
| R6 | Participants unavailable · open | No participant outcomes are claimed. | Confirm consent and availability before the planned walkthrough. Keep developer checks separate. |
| R7 | External BI expands scope · deferred | Local reports and CSV and Excel exports support the demo. | If a BI integration becomes required, estimate it separately before changing scope. |
| R8 | Draft or outdated result enters the management report · monitored | Workflow tests cover stale writes, review locks and publication after approval. | If a draft appears, withhold the affected report, inspect the publication transition and repeat revision tests. |
| R9 | Credentials or local data published · open | The upload package excludes the local database, private key and virtual environment. | Inspect each proposed change, screenshots and test logs for personal data and credentials. Revoke any exposed secrets promptly. |

Review R2, R4, R8 and R9 before tagging the submission. Revisit remaining risks at the next sprint review. See the [verification record](verification.md) for test coverage and limits.
