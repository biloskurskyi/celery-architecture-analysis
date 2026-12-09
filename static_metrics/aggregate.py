import csv
import json
import sys
from collections import defaultdict
from pathlib import Path

RANKS = "ABCDEF"


def top_name(rel):
    parts = rel.split("/")
    if len(parts) == 1:
        return parts[0][:-3], "module"
    return parts[0], "package"


def load(raw_dir, prefix, root):
    out = {}
    for kind in ("raw", "cc", "mi"):
        data = json.loads((raw_dir / f"{prefix}_{kind}.json").read_text())
        out[kind] = {k[len(root):].lstrip("/"): v for k, v in data.items()}
    return out


def flat_blocks(cc):
    for rel, blocks in cc.items():
        if isinstance(blocks, dict):
            continue
        for b in blocks:
            yield rel, b


def summarize(data):
    groups = defaultdict(lambda: {"files": 0, "loc": 0, "sloc": 0, "lloc": 0, "comments": 0,
                                  "cc": [], "ranks": defaultdict(int), "mi": [], "kind": ""})
    for rel, r in data["raw"].items():
        name, kind = top_name(rel)
        g = groups[name]
        g["kind"] = kind
        g["files"] += 1
        g["loc"] += r["loc"]
        g["sloc"] += r["sloc"]
        g["lloc"] += r["lloc"]
        g["comments"] += r["comments"]
    for rel, b in flat_blocks(data["cc"]):
        g = groups[top_name(rel)[0]]
        g["cc"].append(b["complexity"])
        g["ranks"][b["rank"]] += 1
    for rel, m in data["mi"].items():
        if "mi" in m:
            groups[top_name(rel)[0]]["mi"].append(m["mi"])
    return groups


def row(name, g):
    n = len(g["cc"])
    r = [name, g["kind"], g["files"], g["loc"], g["sloc"], g["lloc"], g["comments"], n,
         round(sum(g["cc"]) / n, 2) if n else "", max(g["cc"]) if n else ""]
    r += [round(100 * g["ranks"][k] / n, 1) if n else "" for k in RANKS]
    r += [round(sum(g["mi"]) / len(g["mi"]), 1) if g["mi"] else "",
          round(min(g["mi"]), 1) if g["mi"] else ""]
    return r


def total(groups):
    t = {"files": 0, "loc": 0, "sloc": 0, "lloc": 0, "comments": 0, "cc": [],
         "ranks": defaultdict(int), "mi": [], "kind": "total"}
    for g in groups.values():
        for k in ("files", "loc", "sloc", "lloc", "comments"):
            t[k] += g[k]
        t["cc"] += g["cc"]
        t["mi"] += g["mi"]
        for k, v in g["ranks"].items():
            t["ranks"][k] += v
    return t


HEADER = ["name", "kind", "files", "loc", "sloc", "lloc", "comment_lines", "blocks", "cc_avg", "cc_max",
          "rank_A_pct", "rank_B_pct", "rank_C_pct", "rank_D_pct", "rank_E_pct", "rank_F_pct",
          "mi_avg", "mi_min"]


def main():
    raw_dir, out_dir = Path(sys.argv[1]), Path(sys.argv[2])
    data = load(raw_dir, "celery", "celery-src/celery")
    groups = summarize(data)
    with (out_dir / "static_by_package.csv").open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(HEADER)
        for name in sorted(groups, key=lambda n: (groups[n]["kind"] != "package", -groups[n]["sloc"])):
            w.writerow(row(name, groups[name]))
        w.writerow(row("TOTAL celery", total(groups)))
    blocks = sorted(flat_blocks(data["cc"]), key=lambda x: -x[1]["complexity"])
    with (out_dir / "top_complex.csv").open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["n", "name", "type", "file", "line", "cc", "rank"])
        for i, (rel, b) in enumerate(blocks[:15], 1):
            name = f'{b["classname"]}.{b["name"]}' if b.get("classname") else b["name"]
            w.writerow([i, name, b["type"], f"celery/{rel}", b["lineno"], b["complexity"], b["rank"]])
    with (out_dir / "headline_other.csv").open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["project"] + HEADER[2:])
        w.writerow(["celery"] + row("", total(groups))[2:])
        for prefix, root in (("kombu", "kombu-src/kombu"), ("billiard", "billiard-src/billiard")):
            if (raw_dir / f"{prefix}_raw.json").exists():
                w.writerow([prefix] + row("", total(summarize(load(raw_dir, prefix, root))))[2:])
    print("blocks total", len(blocks), "files", sum(g["files"] for g in groups.values()))


main()
