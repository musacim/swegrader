#!/usr/bin/env python3
"""Health check after grading: list every patch that did NOT apply with plain `git apply` (the harness then fell back
to `git apply --reject` or `patch --batch --fuzz=5`, which can drop or REVERSE parts of the fix). For trustworthy
results this list should be empty (or every entry explained).

Reads the per-instance logs that tools write next to report.json:
  grade/grade_sif.py:            <out>/<run_id>/<instance_id>/apply.log
  official swebench harness:     logs/run_evaluation/<run_id>/<model>/<instance_id>/run_instance.log
usage: apply_check.py <dir> [<dir> ...]"""
import glob, os, re, sys

BAD = re.compile(r"patch does not apply|already exists in working directory|patch failed|Reversed \(or previously applied\)"
                 r"|Hunk #\d+ FAILED|Patch Apply Failed")
bad, n = [], 0
for d in sys.argv[1:]:
    for f in glob.glob(os.path.join(d, "**", "apply.log"), recursive=True) + glob.glob(os.path.join(d, "**", "run_instance.log"), recursive=True):
        n += 1
        if BAD.search(open(f, errors="replace").read()):
            bad.append(os.path.basename(os.path.dirname(f)))
print(f"logs checked: {n} | patches that needed a fallback or failed: {len(bad)}")
for i in sorted(bad):
    print("  " + i)
sys.exit(1 if bad else 0)
