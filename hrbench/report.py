"""Compare models side by side from the results files.

Usage:
  python -m hrbench.report                                   # every model in results/
  python -m hrbench.report results/a_k3.json results/b_k3.json

Writes results/comparison.md and prints it. API/infrastructure errors are excluded,
and pass^k is only shown for a task when all k runs completed.
"""
import json
import sys
from pathlib import Path

from .tasks import TASKS

RESULTS = Path(__file__).resolve().parent.parent / "results"


def summarise(path):
    d = json.loads(Path(path).read_text())
    k = d["k"]
    rows = {}
    for t in TASKS:
        rs = [r for r in d["runs"] if r["task"] == t["id"] and not r["error"]]
        if not rs:
            rows[t["id"]] = None
            continue
        rows[t["id"]] = dict(
            n=len(rs),
            pass1=sum(r["passed"] for r in rs) / len(rs),
            passk=all(r["passed"] for r in rs) if len(rs) >= k else None,
            partial=sum(r["partial"] for r in rs) / len(rs),
            steps=sum(r["steps"] for r in rs) / len(rs),
        )
    done = [r for r in rows.values() if r]
    full = [r["passk"] for r in done if r["passk"] is not None]
    overall = dict(
        tasks=len(done),
        runs=sum(r["n"] for r in done),
        planned=k * len(TASKS),
        pass1=sum(r["pass1"] for r in done) / len(done) if done else None,
        passk=(sum(full), len(full)),
        partial=sum(r["partial"] for r in done) / len(done) if done else None,
    )
    return d["label"], k, rows, overall


def pct(x):
    return "n/a" if x is None else f"{x:.0%}"


def main(paths):
    if not paths:
        paths = sorted(p for p in RESULTS.glob("*_k*.json") if not p.name.startswith(("oracle", "empty")))
    models = [summarise(p) for p in paths]
    out = ["# HR-Bench Mini: model comparison", ""]
    out.append("Each cell: **fully correct** (pass@1) · partial credit · completed runs. "
               "API errors are excluded, not counted as wrong.")
    out.append("")
    out.append("| Task | " + " | ".join(m[0] for m in models) + " |")
    out.append("|---|" + "---|" * len(models))
    for t in TASKS:
        cells = []
        for _, k, rows, _ in models:
            r = rows[t["id"]]
            cells.append("not run" if r is None else f"**{pct(r['pass1'])}** · {pct(r['partial'])} · {r['n']}/{k}")
        out.append(f"| {t['id']} ({t['difficulty']}) | " + " | ".join(cells) + " |")
    out.append("| **Overall** | " + " | ".join(
        f"**{pct(o['pass1'])}** · {pct(o['partial'])} · {o['runs']}/{o['planned']} runs" for _, _, _, o in models) + " |")
    out.append("| pass^k (every run correct) | " + " | ".join(
        f"{o['passk'][0]} of {o['passk'][1]} tasks" for _, _, _, o in models) + " |")
    out.append("")
    text = "\n".join(out)
    (RESULTS / "comparison.md").write_text(text + "\n")
    print(text)


if __name__ == "__main__":
    main(sys.argv[1:])
