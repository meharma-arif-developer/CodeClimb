# Project plan (charter, WBS, schedule, risks, cost)
## Charter
Goal: a working programming learning platform for a university Software Engineering project. Scope: see SRS. Out of scope: other languages, teacher module, email delivery. Success: acceptance criteria in the final report.
## WBS
1 Planning and architecture, 2 Backend foundation and auth, 3 Public site and content, 4 Student dashboard, 5 Coding engine, 6 Learning intelligence, 7 Admin panel, 8 Advanced features, 9 Testing and documentation.
```mermaid
gantt
    dateFormat YYYY-MM-DD
    title Schedule (relative weeks, adjust to your calendar)
    section Build
    Planning and foundation :a1, 2026-01-05, 14d
    Public site and dashboard :a2, after a1, 14d
    Coding engine :a3, after a2, 10d
    Intelligence and admin :a4, after a3, 17d
    Advanced features :a5, after a4, 10d
    Testing and documentation :a6, after a5, 7d
```
## Risk register
| Risk | Likelihood | Impact | Mitigation |
|---|---|---|---|
| Judge0 free tier limits or downtime | High | High | Graceful "Internal Execution Error", never accepted on failure; self-host option via base URL |
| Wrong expected output in a challenge | Medium | Medium | Verify seeds on real Judge0; admin can edit tests |
| Plagiarism false positives | Medium | Medium | Flags are for human review only |
| Secrets committed to Git | Medium | High | `.env` in `.gitignore`, `.env.example` only |
| Scope creep | High | Medium | Core first, optional features last |
## Cost estimation
All tools are free (Python, Flask, SQLite, Bootstrap, Judge0 free tier). The cost is effort. Estimate only (replace with your team's real hours): planning 20 h, backend 40 h, public site 30 h, dashboard 25 h, coding engine 40 h, intelligence 25 h, admin 35 h, advanced 25 h, testing and docs 30 h = about 270 person-hours.
