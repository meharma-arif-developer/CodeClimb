# Test plan and results
Tools: pytest and the Flask test client. Run: `python -m pytest`. Judge0 is replaced by a fake runner in tests.
## Automated tests per file
| File | Tests |
|---|---|
| tests/test_admin.py | 29 |
| tests/test_auth.py | 11 |
| tests/test_courses.py | 12 |
| tests/test_integration.py | 1 |
| tests/test_learning.py | 9 |
| tests/test_phase8.py | 10 |
| tests/test_security.py | 7 |
| tests/test_student.py | 6 |
| tests/test_submissions.py | 10 |

Areas: authentication and roles, courses and progress, dashboard statistics, evaluation verdicts, scoring, hints, streaks, achievements, recommendations, admin CRUD and permissions, similarity, leaderboard privacy, assessments, security (CSRF, rate limit, headers, XSS, SQL injection strings, hidden-test protection), one full end-to-end journey.
## Manual tests still required
| Test | Expected |
|---|---|
| Submit correct Hello World with a real Judge0 key | Accepted, +10 points |
| Submit a program with a syntax error | Compilation Error with message |
| Infinite loop | Time Limit Exceeded |
| Monaco editor loads, syntax colours, Reset works | Yes |
| Paste restriction on in Settings | Ctrl+V is blocked in the editor |
| Chart on dashboard renders | Bar chart appears |
| Phone and tablet widths | Pages usable, no horizontal scrolling |
