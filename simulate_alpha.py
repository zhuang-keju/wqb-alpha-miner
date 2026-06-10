import argparse
import csv
import pickle
import time
from pathlib import Path

BRAIN = "https://api.worldquantbrain.com"
SESSION_FILE = "wqb_session.pkl"

DEFAULT_SETTINGS = {
    "instrumentType": "EQUITY",
    "region": "USA",
    "universe": "TOP3000",
    "delay": 1,
    "decay": 4,
    "neutralization": "SUBINDUSTRY",
    "truncation": 0.08,
    "pasteurization": "ON",
    "unitHandling": "VERIFY",
    "nanHandling": "ON",
    "language": "FASTEXPR",
    "visualization": False,
}


def load_session(path=SESSION_FILE):
    if not Path(path).exists():
        print(f"{path} not found, logging in first...")
        import login
        return login.login(session_file=path)
    with open(path, "rb") as f:
        return pickle.load(f)


def submit(s, code, settings):
    payload = {"type": "REGULAR", "settings": settings, "regular": code}
    r = s.post(f"{BRAIN}/simulations", json=payload)
    print("submit", r.status_code, code[:120])
    if r.status_code not in (200, 201):
        print(r.text[:1000])
        return None
    return r.headers.get("Location")


def read_alpha(s, alpha_id):
    r = s.get(f"{BRAIN}/alphas/{alpha_id}")
    if r.status_code != 200:
        print("read alpha failed", alpha_id, r.status_code, r.text[:500])
        return {}
    return r.json()

def flatten_result(field, code, alpha_id, alpha_json):
    if not alpha_json:
        return {
            "field": field,
            "code": code,
            "alpha_id": alpha_id,
            "error": "missing_alpha_json",
        }

    settings = alpha_json.get("settings", {}) or {}
    regular = alpha_json.get("regular", {}) or {}
    isv = alpha_json.get("is", {}) or {}
    checks = isv.get("checks", []) or []

    row = {
        # input / identity
        "field": field,
        "code": code,
        "alpha_id": alpha_id,

        # alpha metadata
        "type": alpha_json.get("type"),
        "author": alpha_json.get("author"),
        "grade": alpha_json.get("grade"),
        "stage": alpha_json.get("stage"),
        "status": alpha_json.get("status"),
        "origin": alpha_json.get("origin"),
        "dateCreated": alpha_json.get("dateCreated"),
        "dateSubmitted": alpha_json.get("dateSubmitted"),
        "dateModified": alpha_json.get("dateModified"),

        # regular alpha info
        "regular_code": regular.get("code"),
        "regular_description": regular.get("description"),
        "operatorCount": regular.get("operatorCount"),

        # settings
        "instrumentType": settings.get("instrumentType"),
        "region": settings.get("region"),
        "universe": settings.get("universe"),
        "delay": settings.get("delay"),
        "decay": settings.get("decay"),
        "neutralization": settings.get("neutralization"),
        "truncation": settings.get("truncation"),
        "pasteurization": settings.get("pasteurization"),
        "unitHandling": settings.get("unitHandling"),
        "nanHandling": settings.get("nanHandling"),
        "maxTrade": settings.get("maxTrade"),
        "maxPosition": settings.get("maxPosition"),
        "language": settings.get("language"),
        "visualization": settings.get("visualization"),
        "startDate": settings.get("startDate"),
        "endDate": settings.get("endDate"),

        # IS metrics
        "is_pnl": isv.get("pnl"),
        "is_bookSize": isv.get("bookSize"),
        "is_longCount": isv.get("longCount"),
        "is_shortCount": isv.get("shortCount"),
        "is_turnover": isv.get("turnover"),
        "is_returns": isv.get("returns"),
        "is_drawdown": isv.get("drawdown"),
        "is_margin": isv.get("margin"),
        "is_sharpe": isv.get("sharpe"),
        "is_fitness": isv.get("fitness"),
        "is_startDate": isv.get("startDate"),

        # backward-compatible old column names
        "sharpe": isv.get("sharpe"),
        "fitness": isv.get("fitness"),
        "returns": isv.get("returns"),
        "turnover": isv.get("turnover"),
        "drawdown": isv.get("drawdown"),
        "margin": isv.get("margin"),

        # nullable future fields
        "has_train": alpha_json.get("train") is not None,
        "has_test": alpha_json.get("test") is not None,
        "has_prod": alpha_json.get("prod") is not None,

        # compact summaries
        "checks": ";".join(f"{c.get('name')}:{c.get('result')}" for c in checks),
        "classifications": ";".join(
            c.get("id", "") for c in (alpha_json.get("classifications") or [])
        ),
        "tags": ";".join(alpha_json.get("tags") or []),
    }

    # Expand checks into columns:
    # check_LOW_SHARPE_result, check_LOW_SHARPE_value, check_LOW_SHARPE_limit, etc.
    for c in checks:
        name = c.get("name")
        if not name:
            continue

        prefix = f"check_{name}"
        row[f"{prefix}_result"] = c.get("result")
        row[f"{prefix}_value"] = c.get("value")
        row[f"{prefix}_limit"] = c.get("limit")

        # useful for MATCHES_COMPETITION
        if "competitions" in c:
            row[f"{prefix}_competitions"] = ";".join(
                comp.get("id", "") for comp in (c.get("competitions") or [])
            )

    # Convenient aliases for important hidden metrics
    row["subuniverse_sharpe"] = row.get("check_LOW_SUB_UNIVERSE_SHARPE_value")
    row["subuniverse_sharpe_limit"] = row.get("check_LOW_SUB_UNIVERSE_SHARPE_limit")
    row["subuniverse_sharpe_result"] = row.get("check_LOW_SUB_UNIVERSE_SHARPE_result")

    row["self_corr"] = row.get("check_SELF_CORRELATION_value")
    row["self_corr_limit"] = row.get("check_SELF_CORRELATION_limit")
    row["self_corr_result"] = row.get("check_SELF_CORRELATION_result")

    row["low_sharpe_result"] = row.get("check_LOW_SHARPE_result")
    row["low_fitness_result"] = row.get("check_LOW_FITNESS_result")
    row["high_turnover_result"] = row.get("check_HIGH_TURNOVER_result")
    row["low_turnover_result"] = row.get("check_LOW_TURNOVER_result")
    row["weight_concentration_result"] = row.get("check_CONCENTRATED_WEIGHT_result")

    return row
    
def run_parallel(s, tasks, settings, max_parallel=3, out_csv="sim_results.csv"):
    todo = list(tasks)
    jobs = []
    rows = []
    out_path = Path(out_csv)

    while todo or jobs:
        while todo and len(jobs) < max_parallel:
            task = todo.pop(0)
            loc = submit(s, task["code"], settings)
            if loc:
                jobs.append({**task, "loc": loc})
            else:
                rows.append({"field": task.get("field", ""), "code": task["code"], "error": "submit_failed"})

        if not jobs:
            break

        time.sleep(5)
        still = []
        for job in jobs:
            r = s.get(job["loc"])
            if r.status_code != 200:
                print("poll failed", job.get("field"), r.status_code, r.text[:300])
                still.append(job)
                continue

            js = r.json()
            if "alpha" not in js:
                print("running", job.get("field", ""), js.get("progress"))
                still.append(job)
                continue

            alpha_id = js["alpha"]
            alpha_json = read_alpha(s, alpha_id)
            row = flatten_result(job.get("field", ""), job["code"], alpha_id, alpha_json)
            rows.append(row)
            print("DONE", row)

            # Save after every completed simulation, so tmux/server accidents lose less work.
            keys = sorted(set().union(*(r.keys() for r in rows)))
            with open(out_path, "w", newline="", encoding="utf-8") as f:
                w = csv.DictWriter(f, fieldnames=keys)
                w.writeheader()
                w.writerows(rows)

        jobs = still

    print("saved", out_path)
    return rows


def read_codes_from_file(path):
    tasks = []
    with open(path, "r", encoding="utf-8") as f:
        for i, line in enumerate(f, 1):
            code = line.strip()
            if not code or code.startswith("#"):
                continue
            tasks.append({"field": f"line_{i}", "code": code})
    return tasks


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--code", help="one Fast Expression alpha to simulate")
    ap.add_argument("--file", help="text file, one alpha per line")
    ap.add_argument("--out", default="sim_results.csv")
    ap.add_argument("--parallel", type=int, default=3)
    args = ap.parse_args()

    if bool(args.code) == bool(args.file):
        raise SystemExit("use exactly one of --code or --file")

    tasks = [{"field": "manual", "code": args.code}] if args.code else read_codes_from_file(args.file)
    s = load_session()
    run_parallel(s, tasks, DEFAULT_SETTINGS, max_parallel=args.parallel, out_csv=args.out)
