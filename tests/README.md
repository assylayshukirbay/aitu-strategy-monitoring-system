# Monitoring tests

Run `python -m pytest -q` using the project's virtual environment from the folder containing pytest.ini. Django creates a separate test database. PostgreSQL test users need permission to create databases.

- test_monitoring.py covers the original PA2 rules, validation, access boundaries, CRUD and reporting.
- test_review.py covers role-specific home pages, shared overview, management percentages, admin search, review transitions, revisions, role separation, activity, password recovery, exports and relaunch behaviour.

Use START_HERE_RU.md for the manual demo.
