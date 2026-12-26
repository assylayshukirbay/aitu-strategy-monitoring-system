# ADR-01 · Application boundary

Accepted for the local proof of concept.

## Decision and driver

One modular Django application keeps authorisation and edits in one transaction boundary (FR-03, 04).

## Alternative and trade-off

Separate services allow independent releases but introduce network failures. One deployment couples release timing.

## Review condition

Split only if a separate integration needs independent scaling.
