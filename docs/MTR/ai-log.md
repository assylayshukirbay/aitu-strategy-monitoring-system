# AI Use Log for the Midterm Review

**AITU Strategy Monitoring System**  
Assylay Shukirbay, SE-2406  
Individual Capstone Project, 27 December 2026

## AI Use Statement

For the Midterm Review, I extended my PA2 prototype with a focus on KPI submission, revision and approval. I chose the interface design, tested the application on Windows and requested changes to the navigation and notifications. I managed the YouTrack tasks, committed the changes and opened pull request #9.

I used OpenAI ChatGPT and Codex to explore design options, generate and revise Django code and tests, troubleshoot setup issues, and draft the report and supporting documentation. I ran all 84 tests locally. Codex ran additional checks on SQLite and PostgreSQL. The key prompts and decisions are recorded in docs/MTR/ai-log.md.

## Starting point

PA2 already included a Django prototype with annual KPI records, department access restrictions, English and Russian interfaces, CSV export and 46 automated tests. The entries below cover the MTR changes. They summarise my requests in English.

## Key prompts and decisions

### 1. Define the scope

**Request.** Compare the MTR requirements with the PA2 prototype and suggest a workflow I can demonstrate from start to finish.

**Outcome.** I chose to demonstrate how a department corrects a result before strategy staff approve it. I kept corporate sign-in and Power BI outside the demonstration.

### 2. Refine the interface

**Request.** Show me login screen options before changing the code. Keep the centre white, add subtle blue waves at the sides and simplify the typography.

**Outcome.** I selected the design, tested it in my browser and requested a softer gradient. AI tools helped create the artwork and update the templates and styles.

### 3. Add the KPI review workflow

**Request.** Extend the existing application with role-specific dashboards, KPI review, change history and reporting.

**Outcome.** ChatGPT and Codex helped implement the models, migrations, views and tests. The demonstration follows a result of 28 against a target of 30. The department corrects it to 31, and management sees the new value after approval.

### 4. Make notifications consistent

**Request.** Explain the process of checking the workflow under different accounts.

**Outcome.** I ran the suite in PowerShell. All 84 tests passed in 14.93 seconds. The separate Linux runs passed the same 84 cases on SQLite and PostgreSQL. The browser walkthrough used synthetic KPI results.

### 5. Prepare the report

**Request.** Compare progress with the PA2 plan and prepare a Word draft, and an updated risk register for review.

**Outcome.** AI assistance covered the draft text and evidence tables. The report distinguishes the original PA2 backlog from the six MTR tasks in YouTrack.

### 6. Organise the repository evidence

**Request.**  Help finalize the work.

**Outcome.** I created the [YouTrack tasks](https://assylay.youtrack.cloud/projects/AITUSM/issues), made three initial commits on `mtr-prototype` and opened [pull request #9](https://github.com/assylayshukirbay/aitu-strategy-monitoring-system/pull/9). At the time of the screenshots, AITUSM-12 through AITUSM-16 were complete and AITUSM-17 was in progress.