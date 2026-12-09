"""Runs the REAL submit pipeline with real compiled C++ (g++ replaces Judge0 here, in tests only)."""
import hashlib, os, shutil, subprocess, tempfile
import pytest
from app.models import Challenge
from app.services import judge0_service
from app.services.seed_service import seed_cpp_course, seed_challenges
from seeds.reference_solutions import SOLUTIONS, HEADER
from tests.conftest import register, login

pytestmark = pytest.mark.skipif(shutil.which("g++") is None, reason="g++ not installed")
_DIR, _CACHE = tempfile.mkdtemp(), {}


def local_run(source, stdin, tl, mem, language="cpp"):
    base = {"status_id": 3, "stdout": "", "stderr": "", "compile_output": "", "time_ms": 1, "memory_kb": 1}
    key = hashlib.md5(source.encode()).hexdigest()
    exe = os.path.join(_DIR, key)
    if key not in _CACHE:
        open(exe + ".cpp", "w").write(source)
        c = subprocess.run(["g++", "-O2", "-o", exe, exe + ".cpp"], capture_output=True, text=True)
        _CACHE[key] = c.stderr if c.returncode else None
    if _CACHE[key]:
        return {**base, "status_id": 6, "compile_output": _CACHE[key]}
    try:
        r = subprocess.run([exe], input=stdin, capture_output=True, text=True, timeout=min(tl, 2))
    except subprocess.TimeoutExpired:
        return {**base, "status_id": 5}
    if r.returncode:
        return {**base, "status_id": 11, "stderr": r.stderr or f"exit code {r.returncode}"}
    return {**base, "stdout": r.stdout}


@pytest.fixture
def real(app, client, monkeypatch):
    seed_cpp_course(); seed_challenges()
    monkeypatch.setattr(judge0_service, "run_one", local_run)
    register(client); login(client)
    return client


def submit(client, cid, code):
    return client.post("/api/submit", json={"challenge_id": cid, "source_code": code}).get_json()


def test_every_seeded_challenge_is_solved_by_its_reference_solution(real):
    challenges = Challenge.query.all()
    assert {c.slug for c in challenges} == set(SOLUTIONS)
    for c in challenges:
        r = submit(real, c.id, HEADER + SOLUTIONS[c.slug])
        assert r["status"] == "Accepted" and r["passed"] == r["total"], (c.slug, r["status"])


@pytest.mark.parametrize("code,status", [
    ("int main(){ cout << 1 }", "Compilation Error"),
    ('#include <iostream>\nint main(){std::cout<<"nope";}', "Wrong Answer"),
    ("int main(){while(1){}}", "Time Limit Exceeded"),
    ("int main(){return 3;}", "Runtime Error")])
def test_real_verdicts(real, code, status):
    r = submit(real, 1, "#include <bits/stdc++.h>\nusing namespace std;\n" + code)
    assert r["status"] == status and r["points_awarded"] == 0
