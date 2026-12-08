import os
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import time
import uuid
import json
import ctypes
from ctypes import wintypes
import urllib.request
import urllib.error
import urllib.parse
from concurrent.futures import ThreadPoolExecutor, as_completed

# --- Native Win32 Memory & CPU Helpers ---
class PROCESS_MEMORY_COUNTERS_EX(ctypes.Structure):
    _fields_ = [
        ('cb', wintypes.DWORD),
        ('PageFaultCount', wintypes.DWORD),
        ('PeakWorkingSetSize', ctypes.c_size_t),
        ('WorkingSetSize', ctypes.c_size_t),
        ('QuotaPeakPagedPoolUsage', ctypes.c_size_t),
        ('QuotaPagedPoolUsage', ctypes.c_size_t),
        ('QuotaPeakNonPagedPoolUsage', ctypes.c_size_t),
        ('QuotaNonPagedPoolUsage', ctypes.c_size_t),
        ('PagefileUsage', ctypes.c_size_t),
        ('PeakPagefileUsage', ctypes.c_size_t),
        ('PrivateUsage', ctypes.c_size_t),
    ]

class FILETIME(ctypes.Structure):
    _fields_ = [('dwLow', wintypes.DWORD), ('dwHigh', wintypes.DWORD)]

def get_child_pids(parent_pid: int) -> list:
    import subprocess
    cmd = f'wmic process where (ParentProcessId={parent_pid}) get ProcessId'
    res = subprocess.run(cmd, shell=True, capture_output=True, text=True)
    return [int(p) for p in res.stdout.strip().split() if p.isdigit()]

def get_process_memory_mb(pid: int) -> float:
    h = ctypes.windll.kernel32.OpenProcess(0x0410, False, pid)
    if not h:
        return 0.0
    try:
        counters = PROCESS_MEMORY_COUNTERS_EX()
        counters.cb = ctypes.sizeof(counters)
        ctypes.windll.psapi.GetProcessMemoryInfo(h, ctypes.byref(counters), counters.cb)
        rss = counters.WorkingSetSize / (1024 * 1024)
    finally:
        ctypes.windll.kernel32.CloseHandle(h)

    # Sum child processes if any exist
    for cpid in get_child_pids(pid):
        h_c = ctypes.windll.kernel32.OpenProcess(0x0410, False, cpid)
        if h_c:
            try:
                c_counters = PROCESS_MEMORY_COUNTERS_EX()
                c_counters.cb = ctypes.sizeof(c_counters)
                ctypes.windll.psapi.GetProcessMemoryInfo(h_c, ctypes.byref(c_counters), c_counters.cb)
                rss += c_counters.WorkingSetSize / (1024 * 1024)
            finally:
                ctypes.windll.kernel32.CloseHandle(h_c)
    return rss

def get_process_cpu_time_s(pid: int) -> float:
    h = ctypes.windll.kernel32.OpenProcess(0x0400, False, pid)
    if not h:
        return 0.0
    try:
        c, e, k, u = FILETIME(), FILETIME(), FILETIME(), FILETIME()
        ctypes.windll.kernel32.GetProcessTimes(h, ctypes.byref(c), ctypes.byref(e), ctypes.byref(k), ctypes.byref(u))
        return ((k.dwHigh << 32) + k.dwLow + (u.dwHigh << 32) + u.dwLow) / 1e7
    finally:
        ctypes.windll.kernel32.CloseHandle(h)

# --- Find Uvicorn PID listening on port 8000 ---
def find_uvicorn_pid():
    import subprocess
    cmd = 'netstat -ano | findstr :8000 | findstr LISTENING'
    res = subprocess.run(cmd, shell=True, capture_output=True, text=True)
    for line in res.stdout.strip().splitlines():
        parts = line.split()
        if len(parts) >= 5 and parts[1].endswith(":8000"):
            return int(parts[4])
    return None

BASE_URL = "http://127.0.0.1:8000"

def _req(method: str, path: str, token: str = None, json_body: dict = None, multipart_file: tuple = None):
    url = f"{BASE_URL}{path}"
    headers = {}
    data = None

    if token:
        headers["Authorization"] = f"Bearer {token}"

    if json_body is not None:
        headers["Content-Type"] = "application/json"
        data = json.dumps(json_body).encode("utf-8")
    elif multipart_file:
        field_name, filename, file_bytes, content_type = multipart_file
        boundary = f"----WebKitFormBoundary{uuid.uuid4().hex}"
        headers["Content-Type"] = f"multipart/form-data; boundary={boundary}"
        body_parts = [
            f"--{boundary}\r\n".encode("utf-8"),
            f'Content-Disposition: form-data; name="{field_name}"; filename="{filename}"\r\n'.encode("utf-8"),
            f"Content-Type: {content_type}\r\n\r\n".encode("utf-8"),
            file_bytes,
            f"\r\n--{boundary}--\r\n".encode("utf-8")
        ]
        data = b"".join(body_parts)

    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    t0 = time.time()
    try:
        with urllib.request.urlopen(req, timeout=35) as resp:
            elapsed = time.time() - t0
            raw = resp.read()
            try:
                parsed = json.loads(raw.decode("utf-8"))
            except Exception:
                parsed = raw
            return resp.status, parsed, elapsed
    except urllib.error.HTTPError as e:
        elapsed = time.time() - t0
        err_body = e.read()
        try:
            parsed = json.loads(err_body.decode("utf-8"))
        except Exception:
            parsed = err_body
        return e.code, parsed, elapsed
    except Exception as e:
        elapsed = time.time() - t0
        return 500, str(e), elapsed

def simulate_user_flow(user_index: int, token: str):
    results = []
    uid = uuid.uuid4().hex[:8]

    # 1. Upload disposable CSV
    csv_content = f"id,metric,value\n1,alpha,100\n2,beta,200\n3,gamma,300\n".encode("utf-8")
    s, d, el = _req("POST", "/api/files/upload", token=token, multipart_file=("file", f"dataset_{uid}.csv", csv_content, "text/csv"))
    results.append(("upload", s, el))
    file_id = d.get("id") if isinstance(d, dict) else None

    # 2. Analytical Execution (Dashboard computation & stats)
    if file_id:
        s, d, el = _req("GET", f"/api/analytics/dashboard/{file_id}", token=token)
        results.append(("analytics_dashboard", s, el))

    # 3. Create Investigation (with trailing slash)
    s, d, el = _req("POST", "/api/v1/investigations/", token=token, json_body={"title": f"Load Test Inv {uid}"})
    results.append(("create_investigation", s, el))
    inv_id = d.get("id") if isinstance(d, dict) else None

    # 4. Attach Source
    if inv_id and file_id:
        s, d, el = _req("POST", f"/api/v1/investigations/{inv_id}/sources", token=token, json_body={"source_id": file_id})
        results.append(("attach_source", s, el))

    # 5. Generate Report (CSV)
    if inv_id:
        s, d, el = _req("POST", f"/api/v1/investigations/{inv_id}/reports", token=token, json_body={"format": "csv", "title": f"Report_{uid}"})
        results.append(("generate_report", s, el))
        rep_id = d.get("id") if isinstance(d, dict) else None

        # 6. Download Report
        if rep_id:
            s, d, el = _req("GET", f"/api/v1/reports/{rep_id}/download", token=token)
            results.append(("download_report", s, el))

    # 7. Deliberate Failure & Recovery Test
    # Intentionally malformed payload:
    s, d, el = _req("POST", "/api/v1/investigations/", token=token, json_body={"invalid_key": 123})
    results.append(("deliberate_bad_request", s, el)) # Expected 422
    # Immediate valid recovery request:
    s, d, el = _req("GET", "/api/v1/investigations/", token=token)
    results.append(("recovery_request", s, el)) # Must succeed with 200

    return results

def pre_authenticate_user(idx: int):
    uid = uuid.uuid4().hex[:8]
    email = f"loadtest_seeded_{idx}_{uid}@example.com"
    password = f"P@ssword123_{uid}"

    s, d, el = _req("POST", "/api/auth/register", json_body={"name": f"User {idx}", "email": email, "password": password})
    login_data = urllib.parse.urlencode({"username": email, "password": password}).encode("utf-8")
    req = urllib.request.Request(f"{BASE_URL}/api/auth/login", data=login_data, headers={"Content-Type": "application/x-www-form-urlencoded"}, method="POST")
    with urllib.request.urlopen(req, timeout=10) as resp:
        token = json.loads(resp.read().decode("utf-8"))["access_token"]
    return token

def run_tier(tier_name: str, concurrency: int, pid: int, user_tokens: list):
    print(f"\n==========================================")
    print(f"RUNNING {tier_name} ({concurrency} concurrent user(s))")
    print(f"==========================================")

    mem_before = get_process_memory_mb(pid)
    cpu_before = get_process_cpu_time_s(pid)
    wall_start = time.time()

    all_results = []
    with ThreadPoolExecutor(max_workers=concurrency) as executor:
        futures = [executor.submit(simulate_user_flow, i, user_tokens[i]) for i in range(concurrency)]
        for fut in as_completed(futures):
            all_results.extend(fut.result())

    wall_duration = time.time() - wall_start
    cpu_after = get_process_cpu_time_s(pid)
    mem_after = get_process_memory_mb(pid)

    cpu_consumed_s = max(0.0, cpu_after - cpu_before)
    cpu_percent = (cpu_consumed_s / max(0.1, wall_duration)) * 100.0

    latencies = [r[2] for r in all_results]
    latencies.sort()

    median_lat = latencies[len(latencies) // 2] if latencies else 0.0
    p95_lat = latencies[int(len(latencies) * 0.95)] if latencies else 0.0

    # Count errors (excluding deliberate_bad_request where 422 is expected)
    non_deliberate = [r for r in all_results if r[0] != "deliberate_bad_request"]
    errors = [r for r in non_deliberate if r[1] not in (200, 201)]
    error_rate = (len(errors) / len(non_deliberate) * 100.0) if non_deliberate else 0.0

    # Check recovery request
    recoveries = [r for r in all_results if r[0] == "recovery_request"]
    recovery_pass = all(r[1] == 200 for r in recoveries)

    metrics = {
        "tier": tier_name,
        "concurrency": concurrency,
        "total_requests": len(all_results),
        "wall_duration_s": round(wall_duration, 2),
        "mem_before_mb": round(mem_before, 2),
        "mem_after_mb": round(mem_after, 2),
        "cpu_percent": round(cpu_percent, 1),
        "median_latency_ms": round(median_lat * 1000, 1),
        "p95_latency_ms": round(p95_lat * 1000, 1),
        "error_rate_pct": round(error_rate, 2),
        "recovery_verified": recovery_pass,
        "under_512mb_budget": mem_after < 512.0,
        "safety_margin_mb": round(512.0 - mem_after, 2)
    }

    print(f"Total Requests: {metrics['total_requests']} in {metrics['wall_duration_s']}s")
    print(f"Memory RSS: {metrics['mem_before_mb']} MB -> {metrics['mem_after_mb']} MB (Budget: 512 MB, Margin: {metrics['safety_margin_mb']} MB)")
    print(f"CPU Utilization: {metrics['cpu_percent']}%")
    print(f"Median Latency: {metrics['median_latency_ms']} ms | p95 Latency: {metrics['p95_latency_ms']} ms")
    print(f"Error Rate: {metrics['error_rate_pct']}% | Recovery Verified: {metrics['recovery_verified']}")

    return metrics

def main():
    pid = find_uvicorn_pid()
    if not pid:
        print("ERROR: Uvicorn PID not found on port 8000")
        sys.exit(1)

    print(f"Monitoring Uvicorn Process PID: {pid}")
    baseline_mem = get_process_memory_mb(pid)
    print(f"Baseline Idle Memory: {baseline_mem:.2f} MB")

    print("\nPre-authenticating virtual user sessions...")
    user_tokens = []
    for i in range(5):
        # We query the DB or generate tokens directly using auth_handler to avoid rate limits
        from auth.auth_handler import create_access_token
        from database.connection import SessionLocal
        from database.models import User
        db = SessionLocal()
        u = User(id=uuid.uuid4(), email=f"vuser_{i}_{uuid.uuid4().hex[:6]}@loadtest.local", name=f"Virtual User {i}", hashed_password="X")
        db.add(u)
        db.commit()
        token = create_access_token({"sub": str(u.id)})
        user_tokens.append(token)
        db.close()
    print(f"Generated {len(user_tokens)} isolated virtual user sessions.")

    tiers_data = []
    tiers_data.append(run_tier("Tier 1: 1 Active User", 1, pid, user_tokens))
    time.sleep(1)
    tiers_data.append(run_tier("Tier 2: 3 Concurrent Users", 3, pid, user_tokens))
    time.sleep(1)
    tiers_data.append(run_tier("Tier 3: 5 Concurrent Users", 5, pid, user_tokens))

    os.makedirs("c:/Users/KIIT/Desktop/InsightForge/backend/evaluation/results", exist_ok=True)
    out_file = "c:/Users/KIIT/Desktop/InsightForge/backend/evaluation/results/load_test_results.json"
    with open(out_file, "w") as f:
        json.dump({"baseline_mem_mb": baseline_mem, "tiers": tiers_data}, f, indent=2)

    print(f"\nSaved raw benchmark data to {out_file}")

if __name__ == "__main__":
    main()
