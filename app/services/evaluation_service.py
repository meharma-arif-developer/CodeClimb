"""Runs code against test cases and decides the verdict. Hidden data never leaves this module."""
from app.services import judge0_service
from app.services.judge0_service import Judge0Error


def normalize(text):
    """Ignore trailing spaces and trailing blank lines; unify line endings."""
    return "\n".join(l.rstrip() for l in (text or "").replace("\r\n", "\n").strip().split("\n"))


def _failure_status(status_id):
    if status_id == 5:
        return "Time Limit Exceeded"
    if status_id == 6:
        return "Compilation Error"
    if status_id in (7, 8, 9, 10, 11, 12, 14):
        return "Runtime Error"
    return "Internal Execution Error"


def evaluate(challenge, source, include_hidden):
    tests = challenge.test_cases if include_hidden else challenge.visible_test_cases
    res = {"status": "Accepted", "passed": 0, "total": len(tests), "time_ms": 0, "memory_kb": 0,
           "message": "", "tests": []}
    if not tests:
        return {**res, "status": "Internal Execution Error", "message": "This challenge has no test cases."}
    for n, t in enumerate(tests, start=1):
        entry = {"n": n, "hidden": t.is_hidden, "passed": False}
        res["tests"].append(entry)
        try:
            r = judge0_service.run_one(source, t.input_data, challenge.time_limit_s, challenge.memory_limit_kb)
        except Judge0Error:
            res.update(status="Internal Execution Error",
                       message="The execution service is unavailable. Your code was not evaluated.")
            break
        res["time_ms"] = max(res["time_ms"], r["time_ms"])
        res["memory_kb"] = max(res["memory_kb"], r["memory_kb"])
        if r["status_id"] != 3:
            res["status"] = _failure_status(r["status_id"])
            # compile/runtime text comes from the student's own program, never from test data
            res["message"] = (r["compile_output"] or r["stderr"] or res["status"])[:2000]
            break
        ok = normalize(r["stdout"]) == normalize(t.expected_output)
        entry["passed"] = ok
        if not t.is_hidden:
            entry.update(input=t.input_data, expected=t.expected_output, actual=r["stdout"][:1000])
        if ok:
            res["passed"] += 1
        else:
            res["status"] = "Wrong Answer"
            break  # stop at first failure; hidden details stay hidden
    if res["status"] == "Accepted" and res["passed"] != res["total"]:
        res["status"] = "Internal Execution Error"  # safety net: never accept an incomplete evaluation
    return res
