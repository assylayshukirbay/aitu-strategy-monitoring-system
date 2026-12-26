# Risk register

All risks belong to Assylay Shukirbay. P estimates the chance of occurrence before W10 ends. High impact threatens accuracy or access control. Medium impact affects time or budget. Rework uses a planning rate of 2,000 KZT/h. R5 is a hypothetical spending cap. These figures are estimates, not invoices.

| ID | Trigger and effect | P | Impact | Cost ₸ | EMV ₸ | Prevention and response | Owner |
| --- | --- | --- | --- | --- | --- | --- | --- |
| R1 | Ambiguous plan symbol changes status | 35% | H · 8 h | 16,000 | 5,600 | Confirm symbols. Flag disputed rows and rerun status tests. | Assylay Shukirbay |
| R2 | Unit sees another unit’s results | 10% | H · 12 h | 24,000 | 2,400 | Test direct URLs. Disable the affected view and retest scope. | Assylay Shukirbay |
| R3 | Missing and zero values merge | 20% | H · 5 h | 10,000 | 2,000 | Keep nullable fields. Reconcile counts with saved rows before export. | Assylay Shukirbay |
| R4 | Database setup fails on demo laptop | 25% | M · 4 h | 8,000 | 2,000 | Rehearse migrations. Switch to a fresh local SQLite demo if needed. | Assylay Shukirbay |
| R5 | Paid hosting becomes necessary | 15% | M · cash | 20,000 | 3,000 | Confirm hosting need first. Use a local demo or seek a university host. | Assylay Shukirbay |
| R6 | Participants unavailable in W9 | 40% | M · 3 h | 6,000 | 2,400 | Invite early. Record a developer walkthrough separately and defer user claims. | Assylay Shukirbay |
| R7 | Extra BI work threatens delivery | 30% | M · 6 h | 12,000 | 3,600 | Freeze MVP scope. Offer filtered CSV and schedule BI separately. | Assylay Shukirbay |

Expected cost equals probability × impact cost. R1 contributes 0.35 × 16,000 = 5,600 KZT. The register totals 21,000 KZT in expected exposure, including 3,000 KZT of potential direct spending. Review weekly and use W8–9 correction time first.

Immediately block a release on a scope leak, even if its expected cost is small. Re-estimate after mitigation and record the next review in YouTrack.
