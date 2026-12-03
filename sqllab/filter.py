"""Filter runs into the dataset and count everything, from the log alone.

    python filter.py                                      # results/runs_v2.jsonl
    python filter.py --runs results/runs_v1_pilot.jsonl   # the v1 pilot

No API call: every stored output is graded again by the verifier, so anyone
can recompute the numbers. Writes:
    dataset/<name>/kept.jsonl       PASS runs  (question, sql, ...)
    dataset/<name>/rejected.jsonl   FAIL runs  (with the verifier's reason)
    results/stats_<name>.md         the counts used in the README
where <name> is the runs file name without "runs_" and ".jsonl".
"""
import argparse
import json
import os
from collections import Counter, defaultdict

from env import make_task
from verifier import verify


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs", default="results/runs_v2.jsonl")
    args = ap.parse_args()
    name = os.path.basename(args.runs).removeprefix("runs_").removesuffix(".jsonl")

    rows = [json.loads(l) for l in open(args.runs, encoding="utf-8") if l.strip()]
    api_errors = [r for r in rows if r["verdict"] == "API_ERROR"]
    graded = [r for r in rows if r["verdict"] != "API_ERROR"]

    kept, rejected, mismatch = [], [], 0
    per_task = defaultdict(list)
    per_template = defaultdict(Counter)
    reasons = Counter()
    tasks = {}
    for r in graded:
        key = (r.get("task_set", "v1"), r["seed"])
        if key not in tasks:
            tasks[key] = make_task(r["seed"], key[0])
        t = tasks[key]
        v = verify(r["output"], t["ref_sql"], t["ordered"], dirty=t["dirty"])
        mismatch += v["verdict"] != r["verdict"]
        rec = {"seed": r["seed"], "attempt": r["attempt"], "template": t["template"],
               "model": r["model"], "question": t["question"], "sql": v["sql"],
               "verdict": v["verdict"], "reason": v["reason"], "output": r["output"]}
        per_task[key].append(v["verdict"] == "PASS")
        per_template[t["template"]][v["verdict"]] += 1
        if v["verdict"] == "PASS":
            kept.append(rec)
        else:
            rejected.append(rec)
            reasons[v["reason"].split(":")[0]] += 1

    # identical (question, sql) pairs among the kept rows
    unique_kept = len({(k["question"], " ".join(k["sql"].split()).lower()) for k in kept})

    os.makedirs(f"dataset/{name}", exist_ok=True)
    for part, data in (("kept", kept), ("rejected", rejected)):
        with open(f"dataset/{name}/{part}.jsonl", "w", encoding="utf-8") as f:
            for rec in data:
                f.write(json.dumps(rec, ensure_ascii=False) + "\n")

    n = len(graded)
    all_pass = sum(all(v) for v in per_task.values())
    all_fail = sum(not any(v) for v in per_task.values())
    mixed = len(per_task) - all_pass - all_fail
    models = sorted({r["model"] for r in rows})
    L = [
        f"# Stats (python filter.py --runs {args.runs})",
        "",
        f"- runs logged: {len(rows)} (model: {', '.join(models)})",
        f"- API errors (not graded, not counted): {len(api_errors)}",
        f"- graded runs: {n}",
        f"- PASS -> dataset/{name}/kept.jsonl: {len(kept)} ({len(kept) / max(n, 1):.1%})",
        f"- FAIL -> dataset/{name}/rejected.jsonl: {len(rejected)}",
        f"- kept rows with a distinct (question, sql) pair: {unique_kept}",
        f"- stored verdict != re-graded verdict: {mismatch}",
        f"- distinct tasks (seeds): {len(per_task)}; distinct question texts: "
        f"{len({tasks[s]['question'] for s in per_task})}",
        f"- tasks all PASS: {all_pass}, all FAIL: {all_fail}, mixed PASS+FAIL: {mixed}",
        "",
        "| template | PASS | FAIL | pass rate |",
        "|---|--:|--:|--:|",
    ]
    for tpl in sorted(per_template):
        c = per_template[tpl]
        tot = c["PASS"] + c["FAIL"]
        L.append(f"| {tpl} | {c['PASS']} | {c['FAIL']} | {c['PASS'] / tot:.0%} |")
    L += ["", "| reject reason | count |", "|---|--:|"]
    L += [f"| {k} | {v} |" for k, v in reasons.most_common()]
    text = "\n".join(L)
    print(text)
    os.makedirs("results", exist_ok=True)
    with open(f"results/stats_{name}.md", "w", encoding="utf-8") as f:
        f.write(text + "\n")


if __name__ == "__main__":
    main()
