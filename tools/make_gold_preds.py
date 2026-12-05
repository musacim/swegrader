#!/usr/bin/env python3
"""Write the dataset's own gold patches as a predictions file, to validate a grading setup: a correct grader marks
every gold patch resolved, so every gold failure is a task your environment cannot grade (fix it or exclude it).

usage: make_gold_preds.py --dataset swebench_verified_test.jsonl --out gold_preds.jsonl [--ids ids.txt]
       (dataset: JSONL export of princeton-nlp/SWE-bench_Verified, split test)"""
import argparse, json

ap = argparse.ArgumentParser()
ap.add_argument("--dataset", required=True); ap.add_argument("--out", required=True); ap.add_argument("--ids")
a = ap.parse_args()
keep = set(open(a.ids).read().split()) if a.ids else None
n = 0
with open(a.out, "w") as w:
    for l in open(a.dataset):
        r = json.loads(l)
        if keep is None or r["instance_id"] in keep:
            w.write(json.dumps({"instance_id": r["instance_id"], "model_name_or_path": "gold", "model_patch": r["patch"]}) + "\n"); n += 1
print(f"{n} gold predictions -> {a.out}")
