# SWE-bench Verified tasks whose GOLD patch failed in an offline Apptainer setup

Found by grading all 500 gold patches (`tools/make_gold_preds.py` + `grade/grade_sif.py`) on compute nodes without
direct internet. Re-run the gold check on your own machines: with internet and Docker most of these pass.

| Task | Why the gold patch failed | Fix |
|---|---|---|
| psf__requests-1724, -1766, -1921, -2317, -2931, -5414 | tests call httpbin.org (connection errors) | internet in the test container, or serve httpbin locally (NVIDIA NeMo Gym does this); else exclude |
| sphinx-doc__sphinx-8475 | link-check test needs internet | internet; else exclude |
| psf__requests-6028, django__django-16502 | a proxy variable leaked into the test container (test asserts no proxies / sees an extra `HTTP_PROXY` header) | keep proxy variables out of the container (grade_sif.py default); both pass then |
| sphinx-doc__sphinx-9711 | the test passes, but pytest ran without `-rA`, so the log has no per-test status | set `PYTEST_ADDOPTS=-rA` in the container, or exclude |
| django__django-10097 | 7 FAIL_TO_PASS auth-template tests fail (known upstream: SWE-bench issues #267, #487) | exclude |
| astropy__astropy-7606 | a PASS_TO_PASS test id that does not exist in the repo (SWE-bench experiments issue #71) | exclude |

`verified488.txt`: the 488 tasks left after excluding all 12 (before the proxy fix). `verified_image_setup_edits.json`:
per task, the image's own uncommitted setup edits (file -> changed lines) that `tools/clean_patch.py` removes from
old patches.
