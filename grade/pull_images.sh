#!/bin/bash
# Convert the official SWE-bench evaluation images to Apptainer SIFs (one per task) for grade/grade_sif.py.
#   usage: pull_images.sh <ids.txt> <sif_dir> [parallel=4]
# Docker Hub limits pulls (anonymous ~100 / 6 h per IP, free account ~200 / 6 h): log in once with
#   apptainer remote login --username <user> docker://docker.io
# and pull in groups if needed. Existing SIFs are skipped, so the script can simply be re-run.
IDS=${1:?ids.txt}; OUT=${2:?sif_dir}; PAR=${3:-4}; mkdir -p "$OUT"
pull() {
  iid=$1; out=$2; repo=${iid%%__*}; name=${iid#*__}; tag="sweb.eval.x86_64.${repo}_1776_${name}"
  [ -s "$out/$tag.sif" ] && { echo "skip $iid"; return; }
  if apptainer pull --force "$out/$tag.tmp.sif" "docker://swebench/$tag:latest" > "$out/$tag.pull.log" 2>&1; then
    mv "$out/$tag.tmp.sif" "$out/$tag.sif"; echo "ok   $iid"
  else
    grep -m1 -iE "TOOMANYREQUESTS|FATAL" "$out/$tag.pull.log" | sed "s/^/FAIL $iid: /"
  fi
}
export -f pull
grep -v '^$' "$IDS" | xargs -P "$PAR" -I{} bash -c "pull {} $OUT"
echo "SIFs in $OUT: $(ls "$OUT"/*.sif 2>/dev/null | grep -vc tmp)"
