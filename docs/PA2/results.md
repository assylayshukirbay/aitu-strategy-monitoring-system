# Local proof-of-concept checks

26 December 2026. Linux x86_64, Python 3.12.16, Django 5.2.20, pytest 9.2.0. Separate disposable test databases. Command in each environment was `python -m pytest -p no:anyio -q --tb=short`. The unrelated anyio plugin was excluded. No project tests were deselected.

## SQLite

```
..............................................                           [100%]
46 passed in 5.09s

```

## PostgreSQL 16.2

```
..............................................                           [100%]
46 passed in 6.18s

```

The same cases ran on both engines. A previous catalogue test matched a second title containing “new”. The rerun uses a unique code. Sixteen status cases, six validation cases, fourteen write requests, three report scenarios and seven additional checks make up the final 46.

## Browser and persistence

Chromium, 1440 × 970, local Django with SQLite. Signed in as strategy, inspected the register and detail, signed out and signed in as unit. Saved 9 for ED-1.1.1 in 2026. The success message appeared. Switched to Russian, opened reports and downloaded demo-2026.csv. After stopping the server, a separate Django shell retrieved 9.00 from that row. The dashboard screenshot predates the update. The Russian report follows it and uses the narrower unit scope.

No performance, user-study or production-readiness conclusion follows from the automated checks.
