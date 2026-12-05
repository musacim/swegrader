#!/usr/bin/env python3
"""Clean already-saved SWE-bench patches (predictions JSONL) so they grade correctly.

Drops, per file entry of each model_patch:
  1. mode-only entries ("old mode 100644 / new mode 100755", no content change)
  2. binary entries ("Binary files ... differ", "GIT binary patch")
  3. NEW files under build/output folders (build/, dist/, target/, .venv/, node_modules/, __pycache__/, ...)
  4. entries equal to the SWE-bench image's own setup edit for that task (data/verified_image_setup_edits.json:
     astropy pyproject.toml pin, sphinx tox.ini / setup.py), in either direction
Edits to existing source files are always kept. Use this only for patches saved WITHOUT clean capture
(capture/clean_capture.sh); clean-captured patches need nothing.

usage: clean_patch.py --in preds.jsonl --out preds_clean.jsonl [--image-edits data/verified_image_setup_edits.json]
"""
import argparse, json, re

BUILD = re.compile(r"(^|/)(build|_build|dist|target|out|bin|obj|\.venv|venv|node_modules|vendor|__pycache__|"
                   r"\.pytest_cache|\.gradle|\.m2|\.cache|[^/]*\.egg-info)/")


def split_files(p):
    s = [m.start() for m in re.finditer(r"(?m)^diff --git ", p)]
    return [p[a:b] for a, b in zip(s, s[1:] + [len(p)])]


def fname(c):
    return c.split("\n", 1)[0].split(" b/", 1)[-1].strip()


def body(c):
    return [l for l in c.split("\n") if l[:1] in ("+", "-") and not l.startswith(("+++", "---"))]


def clean(iid, patch, img):
    keep, why = [], {}
    for c in split_files(patch):
        f = fname(c)
        c2 = "\n".join(l for l in c.split("\n") if not l.startswith(("old mode ", "new mode ")))
        new = re.search(r"(?m)^new file mode", c2)
        content = "\n@@" in c2 or new or re.search(r"(?m)^(deleted file mode|rename (from|to) )", c2)
        if not content:
            why["mode-only"] = why.get("mode-only", 0) + 1; continue
        if "GIT binary patch" in c2 or re.search(r"(?m)^Binary files ", c2):
            why["binary"] = why.get("binary", 0) + 1; continue
        if new and BUILD.search(f):
            why["new build file"] = why.get("new build file", 0) + 1; continue
        ref = img.get(iid, {}).get(f)
        if ref is not None:
            b = body(c2); inv = [("-" if l[0] == "+" else "+") + l[1:] for l in b]
            if sorted(ref) == sorted(b) or sorted(ref) == sorted(inv):
                why["image setup edit"] = why.get("image setup edit", 0) + 1; continue
        keep.append(c2 if c2.endswith("\n") else c2 + "\n")
    return "".join(keep), why


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--in", dest="inp", required=True); ap.add_argument("--out", required=True)
    ap.add_argument("--image-edits", default=None)
    a = ap.parse_args()
    img = json.load(open(a.image_edits)) if a.image_edits else {}
    tot, n = {}, 0
    with open(a.out, "w") as w:
        for l in open(a.inp):
            if not l.strip():
                continue
            d = json.loads(l)
            d["model_patch"], why = clean(d["instance_id"], d.get("model_patch") or "", img)
            for k, v in why.items():
                tot[k] = tot.get(k, 0) + v
            n += bool(why)
            w.write(json.dumps(d) + "\n")
    print(f"patches changed: {n} | entries dropped: {tot}")


if __name__ == "__main__":
    main()
