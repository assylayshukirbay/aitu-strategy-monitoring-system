# Architecture review

## 1. System context

![System context](diagrams/01-context.png)

Four groups exchange plans, actuals, reports or access settings with the application. A spreadsheet exchange would require manual reconciliation. The web boundary runs through config/urls.py. University sign-on and live integrations remain outside it.

[Editable SVG](diagrams/01-context.svg)

## 2. Principal use cases

![Principal use cases](diagrams/02-use-cases.png)

Each role has a primary task after login. Shared reading rights are omitted for clarity. A single editor role would let units change their targets. The scope and change functions in views.py enforce the split.

[Editable SVG](diagrams/02-use-cases.svg)

## 3. Application components

![Application components](diagrams/03-components.png)

A browser submits forms to Django views. The views obtain scoped records through the ORM and use the same rules for entry and display. Calculating status in JavaScript alone could produce different CSV and screen results. See monitoring/rules.py and views.py.

[Editable SVG](diagrams/03-components.svg)

## 4. Data model

![Data model](diagrams/04-data.png)

Read endpoint counts in arrow order. Each KPI belongs to one goal and one department. An Annual row has at most one last editor. An ordinary user has a Profile, while the superuser needs none. Separate year columns would complicate uniqueness checks. See models.py and migration 0001.

[Editable SVG](diagrams/04-data.svg)

## 5. Successful annual update

![Successful annual update](diagrams/05-sequence.png)

A unit posts an actual. Django checks access, loads the row and validates its value before saving. A redirect reloads the detail. Unlike an unrestricted form update, change() writes only the permitted field and edit metadata. A failed check ends the request before saving.

[Editable SVG](diagrams/05-sequence.svg)

## 6. Local deployment

![Local deployment](diagrams/06-deployment.png)

One database is selected at startup in config/settings.py. The default file supports an offline rehearsal. A local PostgreSQL service adds row locking for concurrent updates. Public hosting would require a separate deployment configuration and institutional approval.

[Editable SVG](diagrams/06-deployment.svg)
