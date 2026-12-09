# Software Requirements Specification (summary)
Product: CodeClimb, a web platform for learning programming. Roles: Student, Admin.

## Functional requirements and status
| ID | Requirement | Status |
|---|---|---|
| FR1 | Register, login, logout, forgot password; admins only via CLI | Done |
| FR2 | Public pages: home, about, features, courses, contact, privacy, terms | Done (contact is information only) |
| FR3 | C++ course with 10 topics, lessons, completion tracking | Done |
| FR4 | 20+ C++ challenges, visible and hidden tests | Done (20 challenges) |
| FR5 | Monaco workspace, Run, Submit, Reset, results, history | Implemented, not browser-tested |
| FR6 | Judge0 evaluation with the six verdicts | Implemented, tested with a fake runner only |
| FR7 | Points (no duplicates), streaks, achievements | Done |
| FR8 | 3-level hints, weak topics, recommendations | Done |
| FR9 | Student dashboard with real statistics | Done |
| FR10 | Admin panel: content, students, submissions, reports | Done (no Settings page) |
| FR11 | Similarity flags with human review | Done |
| FR12 | Leaderboard respecting privacy | Done |
| FR13 | Timed assessments | Done (score from accepted solutions in the time window) |
| FR14 | Optional paste restriction | Implemented, not browser-tested |
| FR15 | Python and Java support, teacher role | Not built |

## Non-functional requirements
Security: hashed passwords, CSRF, role checks on the server, ownership checks, rate limits, escaped output, hidden tests never sent to browsers. Usability: responsive Bootstrap layout. Maintainability: blueprints, services, migrations, automated tests. Platform: Windows or any OS with Python 3.11+, SQLite.
