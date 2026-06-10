import argparse
import csv
import pickle
import time
from pathlib import Path

BRAIN = "https://api.worldquantbrain.com"
SESSION_FILE = "wqb_session.pkl"

BASE_PARAMS = {
    "instrumentType": "EQUITY",
    "region": "USA",
    "delay": 1,
    "universe": "TOP3000",
}


def load_session(path=SESSION_FILE):
    if not Path(path).exists():
        print(f"{path} not found, logging in first...")
        import login
        return login.login(session_file=path)
    with open(path, "rb") as f:
        return pickle.load(f)


def get_json(s, path, params=None):
    r = s.get(f"{BRAIN}{path}", params=params)
    print("GET", path, r.status_code)
    if r.status_code != 200:
        print(r.text[:1000])
        raise SystemExit(1)
    return r.json()




def list_datasets(s, limit=100, out="datasets.csv"):
    rows = []
    offset = 0
    while True:
        p = {**BASE_PARAMS, "limit": limit, "offset": offset}
        j = get_json(s, "/data-sets", p)
        batch = j.get("results", [])
        rows.extend(batch)
        print("datasets", offset, len(batch), "/", j.get("count"))
        if offset + limit >= j.get("count", 0) or not batch:
            break
        offset += limit
        time.sleep(0.1)

    with open(out, "w", newline="", encoding="utf-8") as f:
        keys = ["id", "name", "category", "subcategory", "region", "delay", "universe", "coverage", "fieldCount", "userCount", "alphaCount", "valueScore", "description"]
        w = csv.DictWriter(f, fieldnames=keys)
        w.writeheader()
        for x in rows:
            # For /data-sets rows, current universe stats may be top-level or only in /data-sets/{id}; keep this simple.
            w.writerow({
                "id": x.get("id"),
                "name": x.get("name"),
                "category": (x.get("category") or {}).get("name"),
                "subcategory": (x.get("subcategory") or {}).get("name"),
                "region": x.get("region"),
                "delay": x.get("delay"),
                "universe": x.get("universe"),
                "coverage": x.get("coverage"),
                "fieldCount": x.get("fieldCount"),
                "userCount": x.get("userCount"),
                "alphaCount": x.get("alphaCount"),
                "valueScore": x.get("valueScore"),
                "description": x.get("description"),
            })
    print("saved", out, "rows", len(rows))


def dataset_detail(s, dataset_id):
    j = get_json(s, f"/data-sets/{dataset_id}")
    print("id:", j.get("id"))
    print("name:", j.get("name"))
    for x in j.get("data", []):
        if x.get("region") == BASE_PARAMS["region"] and x.get("delay") == BASE_PARAMS["delay"] and x.get("universe") == BASE_PARAMS["universe"]:
            print("matched:", x)
    return j


def ___get_fields(s, dataset_id=None, search=None, limit=20, out="fields.csv"):
    rows = []
    offset = 0
    while True:
        p = {**BASE_PARAMS, "limit": limit, "offset": offset}
        if dataset_id:
            p["dataset.id"] = dataset_id
        if search:
            p["search"] = search
        j = get_json(s, "/data-fields", p)
        print(j)
        batch = j.get("results", [])
        rows.extend(batch)
        print("fields", dataset_id or "ALL", search or "", offset, len(batch), "/", j.get("count"))
        if offset + limit >= j.get("count", 0) or not batch:
            break
        offset += limit
        time.sleep(0.1)

    keys = ["id", "type", "coverage", "userCount", "alphaCount", "dataset", "description"]
    with open(out, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=keys)
        w.writeheader()
        for x in rows:
            ds = x.get("dataset")
            if isinstance(ds, dict):
                ds = ds.get("id") or ds.get("name")
            w.writerow({k: x.get(k) for k in keys if k != "dataset"} | {"dataset": ds})
    print("saved", out, "rows", len(rows))
    return rows


def get_fields(
    s,
    dataset_id=None,
    search=None,
    limit=20,
    out="fields.csv",
    min_alpha_count=None,
    order=None,
    sleep_sec=2.0,
):
    rows = []
    offset = 0

    while True:
        p = {**BASE_PARAMS, "limit": limit, "offset": offset}
        if dataset_id:
            p["dataset.id"] = dataset_id
        if search:
            p["search"] = search
        if min_alpha_count is not None:
            p["alphaCount>="] = min_alpha_count
        if order:
            p["order"] = order

        j = get_json(s, "/data-fields", p)
        batch = j.get("results", [])
        rows.extend(batch)

        print(
            "fields",
            dataset_id or "ALL",
            search or "",
            offset,
            "got", len(batch),
            "/",
            j.get("count"),
        )

        if offset + limit >= j.get("count", 0) or not batch:
            break

        offset += limit
        time.sleep(sleep_sec)

    keys = ["id", "type", "coverage", "userCount", "alphaCount", "dataset", "description"]
    with open(out, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=keys)
        w.writeheader()
        for x in rows:
            ds = x.get("dataset")
            if isinstance(ds, dict):
                ds = ds.get("id") or ds.get("name")
            w.writerow({k: x.get(k) for k in keys if k != "dataset"} | {"dataset": ds})

    print("saved", out, "rows", len(rows))
    return rows


def fetch_fields(
    s,
    dataset_id=None,
    search=None,
    limit=100,
    min_alpha_count=None,
    order=None,
    sleep_sec=0.2,
):
    rows = []
    offset = 0

    while True:
        p = {**BASE_PARAMS, "limit": limit, "offset": offset}
        if dataset_id:
            p["dataset.id"] = dataset_id
        if search:
            p["search"] = search
        if min_alpha_count is not None:
            p["alphaCount>="] = min_alpha_count
        if order:
            p["order"] = order

        j = get_json(s, "/data-fields", p)
        batch = j.get("results", [])
        rows.extend(batch)

        if offset + limit >= j.get("count", 0) or not batch:
            break

        offset += limit
        time.sleep(sleep_sec)

    return rows


def fetch_field_by_id(s, field_id):
    rows = fetch_fields(s, search=field_id, limit=100)
    for row in rows:
        if row.get("id") == field_id:
            return row
    return None


def fetch_field_detail(s, field_id, sleep_on_rate_limit=True):
    """
    精确查询单个 data field:
      GET /data-fields/{field_id}

    成功返回 field json。
    404 返回 None。
    429 可按 Retry-After 等待一次。
    """
    import time

    url = f"{BRAIN}/data-fields/{field_id}"
    r = s.get(url)

    if r.status_code == 200:
        return r.json()

    if r.status_code == 404:
        return None

    if r.status_code == 429 and sleep_on_rate_limit:
        retry_after = int(r.headers.get("Retry-After", "1"))
        time.sleep(retry_after)
        r = s.get(url)
        if r.status_code == 200:
            return r.json()
        if r.status_code == 404:
            return None

    print("GET", url, r.status_code)
    print(r.text[:1000])
    r.raise_for_status()

def field_detail_to_value_info(j):
    if j is None:
        return None

    ds = j.get("dataset") or {}
    cat = j.get("category") or {}
    subcat = j.get("subcategory") or {}

    return {
        "value": j.get("id"),
        "value_type": j.get("type", "UNKNOWN"),
        "family": (cat.get("id") or cat.get("name") or "").lower() or None,
        "source": "wqb_api",
        "dataset_id": ds.get("id"),
        "description": j.get("description"),
        "dataset_name": ds.get("name"),
        "category_name": cat.get("name"),
        "subcategory_name": subcat.get("name"),
    }


def make_raw_codes(fields_csv, out="codes.txt", backfill=120, include_reverse=True):
    codes = []
    with open(fields_csv, "r", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            fid = row["id"]
            typ = row.get("type")
            x = f"vec_avg({fid})" if typ == "VECTOR" else fid
            code = f"rank(ts_backfill({x}, {backfill}))"
            codes.append(code)
            if include_reverse:
                codes.append("-" + code)
    with open(out, "w", encoding="utf-8") as f:
        f.write("\n".join(codes) + "\n")
    print("saved", out, "codes", len(codes))


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)

    sub.add_parser("list")

    p_detail = sub.add_parser("detail")
    p_detail.add_argument("dataset_id")

    p_fields = sub.add_parser("fields")
    p_fields.add_argument("--dataset")
    p_fields.add_argument("--search")
    p_fields.add_argument("--out", default="fields.csv")
    p_fields.add_argument("--limit", type=int, default=20)
    p_fields.add_argument("--min-alpha-count", type=int)
    p_fields.add_argument("--order")
    p_fields.add_argument("--sleep", type=float, default=2.0)

    p_codes = sub.add_parser("codes")
    p_codes.add_argument("fields_csv")
    p_codes.add_argument("--out", default="codes.txt")
    p_codes.add_argument("--backfill", type=int, default=120)
    p_codes.add_argument("--no-reverse", action="store_true")

    args = ap.parse_args()
    s = load_session()

    if args.cmd == "list":
        list_datasets(s)
    elif args.cmd == "detail":
        dataset_detail(s, args.dataset_id)
    elif args.cmd == "fields":
        get_fields(s, dataset_id=args.dataset, search=args.search, limit=args.limit, out=args.out)
    elif args.cmd == "codes":
        make_raw_codes(args.fields_csv, out=args.out, backfill=args.backfill, include_reverse=not args.no_reverse)
