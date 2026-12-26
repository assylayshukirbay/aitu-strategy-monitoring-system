# Requirements and traceability

M = Must, S = Should. A test ID specifies acceptance and does not itself claim a pass. Applies to the 2026–2030 teaching instance. One assigned unit per representative. Roles other than unit have organisation-wide read access. Administration uses the Django console.

| ID | Priority | Capability | Acceptance criterion | Test |
| --- | --- | --- | --- | --- |
| FR-01 | M | Session | Valid login opens the dashboard. Logout blocks direct access to the dashboard and export. | AT-01 |
| FR-02 | M | Catalogue | Strategy staff can create a goal, add, find and rename a KPI, and delete an empty draft. Seeded KPIs survive deletion attempts. | AT-02 |
| FR-03 | M | Annual plan | Only strategy staff can save or clear the plan for a selected KPI and year. Other years retain their values. | AT-03 |
| FR-04 | M | Unit entry | A representative can save an actual for their own unit. Reject fractional counts and shares over the configured limit. | AT-04 |
| FR-05 | M | KPI detail | Show five years, status, last editor and time. Show numeric gaps in units or percentage points. Omit gaps for stages. | AT-05 |
| FR-06 | M | Report | Year and unit filters produce matching register rows, dashboard totals and CSV values in three samples. | AT-06 |
| FR-07 | M | Accounts | An administrator can assign a unit profile. After reassignment the user sees only the new unit’s KPIs. | AT-07 |
| FR-08 | S | Language | Switch EN to RU and back on a filtered report without changing the selection or data. | AT-08 |
| NFR-01 | M | Access | All 12 authorised and forbidden write cases give the expected outcome. No foreign unit row appears in a unit export. | AT-09 |
| NFR-02 | M | Integrity | One record per KPI and year. A saved result survives restart. All 16 status examples match expected labels. | AT-10 |
| NFR-03 | S | Latency | At 500 annual records and ten concurrent readers, p95 is at most 3 s per operation with no HTTP errors. | AT-11 |
| NFR-04 | S | Usability | At least 12 of 15 first attempts across five participants succeed correctly without help. | AT-12 |

## Standards review

| Guidance | Application and evidence |
| --- | --- |
| 29148 [2] | FR-04 identifies the actor and boundary. AT-04 supplies valid, invalid and out-of-scope inputs. NFR-03 fixes the workload and pass threshold. |
| 42010 [3] | Figures 1–2 address staff responsibilities. Figures 3–5 address developer concerns about consistent calculations and writes. Figure 6 addresses setup for the operator. |
| Kazakhstan [4] | Real accounts and editor records could identify staff. Review lawful processing, data minimisation, storage location and access safeguards with the supervisor before a pilot. Applicability is pending. |

## Source key

[1] Astana IT University, “Development Strategy of Astana IT University for 2026–2030,” approved Dec. 17, 2025, protocol 38, sec. 6.3, pp. 53–54, 56–57, 62–63, in Russian. University document listing. https://astanait.edu.kz/ru/about-aitu

[2] ISO/IEC/IEEE 29148:2018, Systems and software engineering — Life cycle processes — Requirements engineering, 2018. https://www.iso.org/standard/72089.html

[3] ISO/IEC/IEEE 42010:2022, Software, systems and enterprise — Architecture description, 2022. https://www.iso.org/standard/74393.html

[4] Republic of Kazakhstan, “On Personal Data and their Protection,” Law No. 94-V, May 21, 2013, Adilet. https://adilet.zan.kz/eng/docs/Z1300000094
