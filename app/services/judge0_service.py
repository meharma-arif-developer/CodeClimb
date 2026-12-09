"""Judge0 client. Student code runs ONLY on Judge0, never inside Flask.
The API key is read from the server environment and never reaches the browser."""
import base64
import time
import requests
from flask import current_app

LANGUAGE_IDS = {"cpp": 54}  # Judge0 CE: C++ (GCC 9.2.0). Add "python": 71, "java": 62 later.


class Judge0Error(Exception):
    """Judge0 unreachable, misconfigured or timed out."""


def _b64(text):
    return base64.b64encode((text or "").encode()).decode()


def _unb64(text):
    return base64.b64decode(text).decode(errors="replace") if text else ""


def run_one(source, stdin, time_limit, memory_kb, language="cpp"):
    cfg = current_app.config
    base = (cfg.get("JUDGE0_BASE_URL") or "").rstrip("/")
    if not base:
        raise Judge0Error("JUDGE0_BASE_URL is not configured")
    headers = {"Content-Type": "application/json"}
    if cfg.get("JUDGE0_API_KEY"):
        headers["X-RapidAPI-Key"] = cfg["JUDGE0_API_KEY"]
        headers["X-RapidAPI-Host"] = cfg.get("JUDGE0_API_HOST", "")
    body = {"language_id": LANGUAGE_IDS[language], "source_code": _b64(source), "stdin": _b64(stdin),
            "cpu_time_limit": time_limit, "memory_limit": memory_kb}
    try:
        r = requests.post(f"{base}/submissions?base64_encoded=true&wait=false", json=body, headers=headers, timeout=10)
        r.raise_for_status()
        token = r.json()["token"]
        for _ in range(20):  # poll up to ~10 seconds
            time.sleep(0.5)
            g = requests.get(f"{base}/submissions/{token}?base64_encoded=true", headers=headers, timeout=10)
            g.raise_for_status()
            d = g.json()
            if d["status"]["id"] > 2:  # 1 = queued, 2 = processing
                return {"status_id": d["status"]["id"], "stdout": _unb64(d.get("stdout")),
                        "stderr": _unb64(d.get("stderr")), "compile_output": _unb64(d.get("compile_output")),
                        "time_ms": int(float(d["time"]) * 1000) if d.get("time") else 0,
                        "memory_kb": d.get("memory") or 0}
    except (requests.RequestException, KeyError, ValueError, TypeError) as exc:
        raise Judge0Error(str(exc)) from exc
    raise Judge0Error("Judge0 did not finish in time")
