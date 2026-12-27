# MTR verification record

On 27 December 2026 the application and tests were copied into a clean Linux workspace. All accounts and indicator results used in these runs were synthetic. Django used isolated test databases. The results below describe this run, not a test on the student's Windows laptop.

| Environment | Result | Elapsed test time |
| --- | --- | ---: |
| Python 3.12.16, Django 5.2.20, SQLite 3.55.0 | 84 passed | 11.80 s |
| Python 3.12.16, Django 5.2.20, PostgreSQL 16.2 | 84 passed | 17.30 s |

Both runs covered the same 84 cases. Django reported no system check issues or pending model changes. All migrations applied on both engines. Execution times are for the automated tests, not page response times.

## Reproduction

Use a fresh environment with the dependencies in the root requirements file. Leave the database settings unset for SQLite. For PostgreSQL use a separate local database, the variables shown in the root environment example and a test account allowed to create disposable databases. Never use live records. Run from the repository root.

```sh
python src/manage.py check
python src/manage.py makemigrations --check --dry-run
python src/manage.py migrate --noinput
python -m pytest -p no:anyio -q --tb=short
```

The optional unrelated anyio plugin was disabled in these runs. The ordinary local command is `python -m pytest -q`.

## What the tests establish

| Capability | Evidence and boundaries |
| --- | --- |
| Local accounts | [Authentication and language](../../tests/test_monitoring.py) and [password reset](../../tests/test_review.py). The local console email backend is for development. Corporate authentication remains disconnected. |
| Department access | [Role coverage](../../tests/test_review.py) verifies landing pages, administrator access and protection of account forms. [Scope checks](../../tests/test_monitoring.py) include restricted data and exports. |
| Review cycle | [Workflow tests](../../tests/test_review.py) exercise return, resubmission, approval, edit locks and visibility of previously published values. |
| Notifications | [Notification tests](../../tests/test_notifications.py) cover personal read status, queue independence, role checks and changes of department. |
| Reports | The monitoring tests check filtered CSV data. The review tests check Excel numeric formats and year comparison. |

## Live demonstration procedure

On a fresh demo database, select ED-1.6.2 for 2026. The target is 30. Submit 28 as the department representative. As strategy staff, start review and return it with a reason. Submit 31 in the department account. Start the second review and approve it. Open the report as management and inspect the change history as strategy staff.

The expected result on this fixture is 16 reported and 11 achieved out of 18 indicators. Prior to approval the counts are 15 and 10. Marking notifications as read must not approve a result. These counts describe the sample strategy data. They do not measure completion of the software project.
