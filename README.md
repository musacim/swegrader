# swegrader: clean, verified grading for SWE-bench Verified

A small protocol and scripts to get SWE-bench Verified scores you can trust, with Docker (official harness) or with
Apptainer only. It fixes three ways a correct fix can silently grade as **unresolved**.

## What goes wrong

1. **Dirty patches.** If the patch is `git diff <base_commit>` of the agent's working tree, it can also contain
   - the evaluation image's own uncommitted setup edits (astropy `pyproject.toml` setuptools pin, sphinx `tox.ini` /
     `setup.py` pins; see `data/verified_image_setup_edits.json`),
   - file-mode flips (`old mode 100644 / new mode 100755`) when the repo was copied,
   - binary files and build output the agent created.

   At grading, `git apply` rejects the whole patch. The harness then tries `patch --batch --fuzz=5`, which treats the
   already-present setup edit as "previously applied" and **reverses** the patch: the tests run on unfixed code.
   In our runs this turned 14-16 of 16 astropy/sphinx tasks in a 100-task set into false failures for every model.
2. **Proxy variables in the test container.** Some tests read the environment (psf__requests-6028,
   django__django-16502) and fail even on the gold patch. Note: Apptainer forwards proxy variables even with `--cleanenv`.
3. **No internet in the test container.** psf__requests tests call httpbin.org; a sphinx link-check test needs network.

## The protocol

**1. Save clean patches (agent side).** Inside the task container, before the agent starts and after it stops:

```bash
source capture/clean_capture.sh          # REPO=/testbed by default
clean_capture_start                      # before the agent runs: commit the starting state as a baseline
# ... agent runs ...
clean_capture_final > patch.diff         # agent's own changes only: no setup edits, no mode flips, no binaries
```

For OpenHands (`OpenHands/benchmarks`, `benchmarks/swebench/run_infer.py`): run the `clean_capture_start` commands
right after the workspace `git reset --hard`, and replace the final `git add -A; git commit; git diff <base_commit> HEAD`
with `clean_capture_final`. NVIDIA NeMo Gym's nv-OpenHands does the same (reset at start, drop binaries).

Already have dirty patches? Clean them instead of re-running:

```bash
python tools/clean_patch.py --in preds.jsonl --out preds_clean.jsonl --image-edits data/verified_image_setup_edits.json
```

**2. Validate the grader with gold patches** on the machine you will grade on. Every gold failure is a task that
environment cannot grade; fix it (internet, no proxy) or exclude it from **all** arms.

```bash
python tools/make_gold_preds.py --dataset swebench_verified_test.jsonl --out gold.jsonl
# then grade gold.jsonl with step 3; expect 500/500 (see data/verified_gold_failures.md for what failed offline)
```

**3. Grade.**
- Docker available (preferred): `bash grade/run_official_docker.sh preds_clean.jsonl myrun`
- Apptainer only:
  ```bash
  bash grade/pull_images.sh ids.txt sifs/ 4          # official images -> SIFs (watch Docker Hub pull limits)
  python grade/grade_sif.py --predictions preds_clean.jsonl --dataset swebench_verified_test.jsonl \
         --sif-dir sifs --run-id myrun --out results --workers 16
  ```
  Needs `pip install swebench==4.1.0` on the host. No proxy reaches the test container unless `GRADE_KEEP_PROXY=1`.

**4. Health checks before trusting numbers.**
- `python tools/apply_check.py results/myrun` (or `logs/run_evaluation/myrun`): must list **no** patch that needed
  `--reject` / `patch --fuzz` or failed to apply.
- Gold check from step 2 passes on every task you report.
- Compare arms on the **same** task set (exclude gold failures from all arms); use a paired test (McNemar) on the
  tasks where the arms disagree.

## Files

| Path | What |
|---|---|
| `capture/clean_capture.sh` | clean patch capture (baseline commit, file modes off, binaries dropped) |
| `tools/clean_patch.py` | clean old patches: mode-only, binary, new build files, image setup edits |
| `tools/make_gold_preds.py` | gold-patch predictions for validating a grading setup |
| `tools/apply_check.py` | list patches that did not apply with plain `git apply` |
| `grade/run_official_docker.sh` | official harness (Docker) + apply check |
| `grade/grade_sif.py` | Apptainer grader replicating swebench 4.1.0 `run_instance` |
| `grade/pull_images.sh` | official evaluation images -> Apptainer SIFs |
| `data/verified_gold_failures.md` | the 12 tasks whose gold patch failed offline, with causes and fixes |
| `data/verified488.txt` | Verified minus those 12 |
| `data/verified_image_setup_edits.json` | per-task image setup edits used by `clean_patch.py` |
