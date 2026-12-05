#!/bin/bash
# Clean patch capture for SWE-bench agent runs. Source this inside the task container (repo at $REPO, default /testbed).
#
#   clean_capture_start   right after the task container starts, BEFORE the agent runs
#   clean_capture_final   after the agent stops; prints the patch to stdout
#
# Why: diffing against the task's base_commit also picks up (a) the SWE-bench image's own setup edits that sit in the
# working tree (astropy pyproject.toml setuptools pin, sphinx tox.ini / setup.py pins), (b) file-mode flips
# (100644 -> 100755) when the repo was copied, and (c) binary files and build output the agent created. `git apply`
# rejects such a patch at grading and the harness's `patch --batch --fuzz=5` fallback can reverse the real fix, so a
# correct fix grades as unresolved. Recording the starting state as a commit and diffing against it keeps only the
# agent's own text changes. Same idea as NVIDIA NeMo Gym's nv-OpenHands capture (reset + drop binaries).
REPO=${REPO:-/testbed}

clean_capture_start() {
  cd "$REPO" || return 1
  git config core.fileMode false
  git add -A
  git -c user.email=agent@local -c user.name=agent commit --no-verify -q --allow-empty -m "agent-start baseline"
  git rev-parse HEAD > "$REPO/.git/AGENT_BASELINE"
}

clean_capture_final() {
  cd "$REPO" || return 1
  local base; base=$(cat "$REPO/.git/AGENT_BASELINE")
  git config core.fileMode false
  git add -A
  # unstage binary files: git cannot apply binary diffs without full index lines
  git diff --cached --numstat "$base" | awk -F'\t' '$1=="-" && $2=="-"{print $3}' | while IFS= read -r f; do git rm --cached -q -- "$f"; done
  git -c core.fileMode=false -c diff.binary=false --no-pager diff --no-color --cached "$base"
}
