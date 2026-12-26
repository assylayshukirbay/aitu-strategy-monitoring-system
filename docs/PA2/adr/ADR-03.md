# ADR-03 · Storage

Accepted for the local proof of concept.

## Decision and driver

Use PostgreSQL for shared writes and SQLite for a local rehearsal (NFR-02).

## Alternative and trade-off

SQLite alone simplifies installation but lacks equivalent row locks. Two engines require two test runs.

## Review condition

Repeat integration tests on the actual shared PostgreSQL version.
