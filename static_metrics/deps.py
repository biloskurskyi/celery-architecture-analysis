import ast
import csv
import sys
from collections import defaultdict
from pathlib import Path

EXTERNAL = ("kombu", "billiard", "vine", "amqp", "click")


def node_of(dotted):
    parts = dotted.split(".")
    return parts[1] if len(parts) > 1 else "__init__"


def module_name(root, path):
    rel = path.relative_to(root.parent).with_suffix("")
    parts = list(rel.parts)
    is_pkg = parts[-1] == "__init__"
    if is_pkg:
        parts = parts[:-1]
    return ".".join(parts), is_pkg


def resolve(mod, is_pkg, node):
    if node.level == 0:
        return node.module or ""
    base = mod.split(".")
    if not is_pkg:
        base = base[:-1]
    base = base[: len(base) - (node.level - 1)]
    return ".".join(base + ([node.module] if node.module else []))


def targets(tree, mod, is_pkg, all_modules):
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for a in node.names:
                yield a.name
        elif isinstance(node, ast.ImportFrom):
            base = resolve(mod, is_pkg, node)
            for a in node.names:
                full = f"{base}.{a.name}"
                yield full if full in all_modules else base


def main():
    root, out_dir = Path(sys.argv[1]), Path(sys.argv[2])
    files = sorted(root.rglob("*.py"))
    mods = {module_name(root, p): p for p in files}
    all_modules = {m for m, _ in mods}
    edges = defaultdict(int)
    ext = defaultdict(lambda: defaultdict(int))
    for (mod, is_pkg), path in mods.items():
        src = node_of(mod) if mod != "celery" else "__init__"
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for t in targets(tree, mod, is_pkg, all_modules):
            head = t.split(".")[0]
            if head == "celery":
                dst = node_of(t) if t != "celery" else "__init__"
                if dst != src:
                    edges[(src, dst)] += 1
            elif head in EXTERNAL:
                ext[src][head] += 1
    nodes = sorted({node_of(m) if m != "celery" else "__init__" for m, _ in mods})
    with (out_dir / "package_deps_edges.csv").open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["from", "to", "imported_names"])
        for (s, d), n in sorted(edges.items(), key=lambda x: -x[1]):
            w.writerow([s, d, n])
    with (out_dir / "package_deps.csv").open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["name", "ca_fan_in_packages", "ce_fan_out_packages", "instability",
                    "imports_in", "imports_out", "kombu_imports", "billiard_imports",
                    "vine_imports", "amqp_imports", "click_imports"])
        rows = []
        for n in nodes:
            ca = len({s for (s, d) in edges if d == n})
            ce = len({d for (s, d) in edges if s == n})
            i_in = sum(v for (s, d), v in edges.items() if d == n)
            i_out = sum(v for (s, d), v in edges.items() if s == n)
            inst = round(ce / (ca + ce), 2) if ca + ce else ""
            rows.append([n, ca, ce, inst, i_in, i_out] + [ext[n][e] for e in EXTERNAL])
        for r in sorted(rows, key=lambda r: -r[1]):
            w.writerow(r)
        w.writerow(["TOTAL", "", "", "", sum(edges.values()), sum(edges.values())]
                   + [sum(ext[n][e] for n in nodes) for e in EXTERNAL])
    print(len(nodes), "nodes", len(edges), "edges", sum(edges.values()), "imports")


main()
