# Architecture and diagrams (all reflect the implemented code)

## System architecture
```mermaid
flowchart TD
    B[Browser: Jinja pages, Bootstrap, Monaco, Chart.js] -->|session cookie + CSRF token| R[Flask blueprints: main, auth, student, courses, challenges, assessments, api, admin]
    R --> S[Services: judge0, evaluation, scoring, streak, achievement, recommendation, similarity, stats, seed, email]
    S --> M[SQLAlchemy models] --> DB[(SQLite + Flask-Migrate)]
    S -->|server side only, key from .env| J[Judge0 API]
```
## Use cases
```mermaid
flowchart LR
    V[Visitor] --> U1(View public pages and courses) & U2(Register / Log in / Reset password)
    S[Student] --> U3(Read lessons, mark complete) & U4(Run and submit C++ code) & U5(Use hints) & U6(View dashboard, progress, achievements) & U7(Take assessment) & U8(Join leaderboard)
    A[Admin] --> U9(Manage courses, lessons, challenges, tests, hints, achievements, assessments) & U10(Manage students) & U11(View submissions and reports) & U12(Review similarity flags)
```
## Submission sequence
```mermaid
sequenceDiagram
    Student->>Flask: POST /api/submit (CSRF token, code)
    Flask->>Flask: login, validate, rate limit
    Flask->>DB: load test cases
    loop each test case
        Flask->>Judge0: run code with limits, poll
        Judge0-->>Flask: status, output, time, memory
    end
    Flask->>Flask: compare output, decide verdict
    Flask->>DB: save submission, points (first accept only), streak, achievements, similarity flag
    Flask-->>Student: verdict, visible test details, hidden pass/fail only
```
## Data flow (level 1)
```mermaid
flowchart LR
    Student -->|code| P1[Evaluate] -->|tests| DB1[(Tests)]
    P1 -->|run request| Judge0 -->|result| P1 -->|submission| DB2[(Submissions)]
    DB2 --> P2[Progress and recommendations] --> Student
    Admin -->|content| P3[Manage content] --> DB1
    DB2 --> P4[Reports and similarity review] --> Admin
```
## ER diagram
```mermaid
erDiagram
    USER ||--o{ SUBMISSION : makes
    USER ||--o{ PROGRESS : tracks
    USER ||--o{ USER_ACHIEVEMENT : earns
    USER ||--o{ ASSESSMENT_ATTEMPT : takes
    COURSE ||--o{ TOPIC : contains
    TOPIC ||--o{ LESSON : has
    TOPIC ||--o{ CHALLENGE : has
    CHALLENGE ||--o{ TEST_CASE : verified_by
    CHALLENGE ||--o{ HINT : offers
    CHALLENGE ||--o{ SUBMISSION : receives
    CHALLENGE ||--o{ ASSESSMENT_QUESTION : used_in
    LESSON ||--o{ PROGRESS : completed_in
    ACHIEVEMENT ||--o{ USER_ACHIEVEMENT : awarded_as
    ASSESSMENT ||--o{ ASSESSMENT_QUESTION : includes
    ASSESSMENT ||--o{ ASSESSMENT_ATTEMPT : attempted_in
```
Key constraints: unique (user, lesson) progress, (user, achievement), (user, assessment) attempt, (challenge, hint level); challenge deletion never cascades to submissions.
