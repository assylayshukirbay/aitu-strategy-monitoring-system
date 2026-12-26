# AITU Strategy Monitoring System

Individual Software Engineering diploma project · Astana IT University · SE-2406  
Assylay Shukirbay · Supervisor Aliya Katyetova

## PA2 · Project Plan, Requirements and Design

This local Django proof of concept follows annual targets and department results for selected indicators from AITU’s 2026–2030 strategy. It includes English and Russian screens, a five-year register, a coverage chart, scoped forms and a filtered CSV export. Earlier materials remain in `prototype/` and `diagrams/`.

- [PA2 Word report](docs/PA2/PA2_Assylay_Shukirbay.docx) · [SRS](docs/PA2/srs.md) · [Backlog](docs/PA2/backlog.md)
- [Architecture and editable diagrams](docs/PA2/architecture.md) · [Decisions](docs/PA2/adr/) · [Screenshots](docs/PA2/ux/)
- [Acceptance protocol](docs/PA2/verification.md) · [Observed results](docs/PA2/results.md) · [Automated tests](tests/test_monitoring.py)
- [Effort and sprints](docs/PA2/schedule.md) · [Risks](docs/PA2/risks.md) · [Feedback](docs/PA2/feedback.md) · [AI log](docs/ai-log.md)
- [YouTrack](https://assylay.youtrack.cloud/projects/AITUSM/issues) · Intended submission tag `pa2`

## Local setup

Tested on Python 3.12. From the folder containing requirements.txt, create a virtual environment and select its Python interpreter. In Windows PowerShell run the following commands.

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe src/manage.py migrate
.\.venv\Scripts\python.exe src/manage.py seed_demo
.\.venv\Scripts\python.exe src/manage.py runserver 127.0.0.1:8000
```

On Linux or macOS run `python3 -m venv .venv` and substitute `.venv/bin/python` for the Windows interpreter above. Visit [the local application](http://127.0.0.1:8000/). Stop with Ctrl+C. After setup, only the server command is needed. Use local demonstration credentials only.

The seed prints a random password once for each newly created user. Save these privately. Running it again keeps existing users and results. Reset a password with `python src/manage.py changepassword unit` from the selected environment.

| Login | Exercise |
|---|---|
| strategy | Create a goal and KPI, rename it, open a year and edit a target. Only a new empty draft can be removed through Rename. |
| unit | Search ED-1.1.1 in KPI register. Open 2026, enter 9, save and confirm the new status. Only Academic affairs is assigned initially. |
| management | Read all units. Filter by year and department in Reports. Download CSV and compare with the table. |
| admin | Use Administration to manage users, profiles and departments. Assign each non-superuser a profile. A unit representative also needs a department. |

For a milestone example, sign in as admin, change the unit profile to Campus services, sign out and reopen CS-4.3.3 as unit. Restore the original profile afterwards. The admin console is Django’s standard console. Only the monitoring screens use the custom two-language design.

## Verification

With the virtual environment selected, run `python src/manage.py check`, `python src/manage.py makemigrations --check --dry-run` and `python -m pytest -q` from the repository root. Pytest creates a separate database. The tests cover comparisons, range validation, roles, cross-unit access, drafts, reporting and session behaviour. Use the acceptance protocol for additional cases.

SQLite is the default. For local PostgreSQL create an empty database owned by a dedicated user, copy `.env.example` to `.env` at the repository root, fill in the connection values and rerun migrate and seed_demo. A separate disposable test role needs permission to create a test database for pytest. Changing the engine does not copy data. Restart after changing settings.

## Data and limitations

The initial plan values are selected from section 6.3 of the [AITU development strategy](https://astanait.edu.kz/ru/about-aitu). See [source key](docs/PA2/srs.md) and [seed mapping](src/monitoring/management/commands/seed_demo.py). Only the initial targets reflect those tables. Results, ownership, local codes, translations and SIM-01 are illustrative. The [baseline](docs/PA2/baseline-2026.csv) uses a clean seed without edits. The default chart counts reporting coverage even when no target exists. Missing values and zero are distinct.

For local study only. Debug mode is enabled. Never expose the server or commit credentials, local keys, database files, private documents or participant records. Use no university passwords. This is an independent student application. Institutional use, indicator mappings and branding require review.

[Chart.js 4.5.1](https://www.chartjs.org/) is bundled locally under its [MIT licence](src/static/chart-license.md). AITU marks belong to the university. Visual references are [DU](https://du.astanait.edu.kz/) and [LMS](https://lms.astanait.edu.kz/). Source assets are [brand.jpg](https://du.astanait.edu.kz/assets/logo.jpg) and [the icon](https://du.astanait.edu.kz/logo192.png).

## Capstone Project – PA1

### Problem Definition and Related Work

The Capstone Project continues the existing individual diploma project: Development of an Automated System for Monitoring and Controlling the Implementation of the AITU Development Strategy.

### Deliverables

- Project proposal and charter
- Evidence of relevance
- Literature review
- Existing system comparison
- Technology comparison
- MVP scope and measurable success criteria
- AI Use Statement

### Documentation

- [PA1 Report](docs/PA1_Assylay_Shukirbay_Capstone_Project%20%281%29.docx)
- [AI Use Log](docs/ai-log%20%282%29.md)

