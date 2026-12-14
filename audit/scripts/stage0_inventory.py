#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
TorahTypeset 2.0.0RED recovery — Stage 0 inventory.

Reads ONLY from git objects (never modifies the work trees) and writes:
  audit/BRANCH_SNAPSHOT.md
  audit/branch-inventory.csv
  audit/input-inventory.csv
  audit/secret-review.md      (names / locations only — never secret values)

Usage: python stage0_inventory.py <repo-path> <output-audit-dir>
"""
import csv
import hashlib
import json
import os
import re
import subprocess
import sys
from datetime import datetime, timezone

REPO = sys.argv[1]
OUT = sys.argv[2]
os.makedirs(OUT, exist_ok=True)

BRANCHES = ["main", "2", "2.0.0RED", "gh-pages"]
KEY_PREFIXES = ("", "fonts/", "red-engine/")  # hashed with sha256 (top-level + fonts + engine)
SKIP_SHA256_PREFIX = ("miktex/", "node_modules/", "input_docx/")
MIKTEX_HASH_KEYS = [
    "miktex/texmfs/install/miktex/bin/x64/lualatex.exe",
    "miktex/texmfs/install/miktex/bin/x64/luatex.exe",
    "miktex/texmfs/install/miktex/bin/x64/miktex-console.exe",
    "miktex/texmfs/install/miktex/bin/x64/pdflatex.exe",
    "miktex/texmfs/install/miktex/bin/x64/xelatex.exe",
    "miktex/texmfs/install/miktex/bin/x64/initexmf.exe",
]


def git(*args, binary=False):
    r = subprocess.run(["git", "-C", REPO] + list(args), capture_output=True)
    if r.returncode != 0:
        raise RuntimeError(r.stderr.decode("utf-8", "replace"))
    return r.stdout if binary else r.stdout.decode("utf-8", "replace")


def sha256_bytes(b):
    return hashlib.sha256(b).hexdigest()


snapshot = {}
trees = {}
blob_cache = {}

for b in BRANCHES:
    sha = git("rev-parse", f"origin/{b}").strip()
    commit = git("cat-file", "-p", sha)
    author = next((l for l in commit.splitlines() if l.startswith("author ")), "")
    committer = next((l for l in commit.splitlines() if l.startswith("committer ")), "")
    ts_match = re.search(r">\s*(\d+)\s+([+-]\d{4})", committer)
    ts = int(ts_match.group(1)) if ts_match else None
    iso = datetime.fromtimestamp(ts, tz=timezone.utc).isoformat() if ts else ""
    snapshot[b] = {
        "sha": sha,
        "short": sha[:8],
        "author": author[7:],
        "committer": committer[10:],
        "commit_time_utc": iso,
        "subject": git("log", "-1", "--format=%s", sha).strip(),
    }
    entries = []
    for rec in git("-c", "core.quotepath=false", "ls-tree", "-r", "--long", sha).splitlines():
        meta, path = rec.split("\t", 1)
        mode, otype, osha, size = meta.split()
        entries.append({"mode": mode, "type": otype, "gitsha": osha, "size": int(size), "path": path})
    trees[b] = entries

tags_out = git("tag", "-l", "--format=%(refname:short) %(objectname) %(creatordate:iso8601)").strip()
tags = [l for l in tags_out.splitlines() if l.strip()]
remotes = git("ls-remote", "--heads", "--tags", "https://github.com/SUGINACH/TorahTypeset.git").strip().splitlines()

# ---------------------------------------------------------------- inventory
inv_rows = []
all_paths = {}
for b in BRANCHES:
    for e in trees[b]:
        all_paths.setdefault(e["path"], {})[b] = e


def blob_bytes(osha):
    if osha not in blob_cache:
        blob_cache[osha] = git("cat-file", "blob", osha, binary=True)
    return blob_cache[osha]


def guess_role(path):
    p = path.replace("\\", "/")
    low = p.lower()
    if p.startswith("miktex/"):
        return "portable-miktex"
    if p.startswith("node_modules/"):
        return "npm-dependency"
    if p.startswith("input_docx/"):
        return "source-docx"
    if p.startswith("red-engine/"):
        return "red-engine"
    if p.startswith("fonts/"):
        return "font"
    if low.endswith(".docx"):
        return "source-docx"
    name = p.rsplit("/", 1)[-1]
    if name == "build.js":
        return "legacy-build-script"
    if name.startswith("build.js."):
        return "legacy-build-backup"
    if name == "ui-server.js":
        return "local-ui-server"
    if name == "index.html":
        return "local-ui"
    if name == "red-renderer.js":
        return "red-adapter"
    if name == "config.json":
        return "user-config"
    if name == "config.personal.bak.json":
        return "user-config-backup"
    if name == "book-plan.json":
        return "book-plan"
    if name in ("proofread-cache.json", "section-notes-cache.json"):
        return "cache"
    if name == "style-profiles.json":
        return "style-profiles"
    if name == "qa-report.json":
        return "qa-report"
    if name == "book.tex":
        return "generated-latex"
    if name == "book.pdf":
        return "generated-pdf"
    if name == "package.json":
        return "npm-manifest"
    if name == "package-lock.json":
        return "npm-lockfile"
    return "other"


VENDOR_PREFIX = ("miktex/", "node_modules/")
for path in sorted(all_paths):
    per = all_paths[path]
    present = [b for b in BRANCHES if b in per]
    first = per[present[0]]
    # vendor trees (portable MiKTeX, npm packages) are listed in audit/ls-tree/<branch>.txt only
    if path.startswith(VENDOR_PREFIX) and path not in MIKTEX_HASH_KEYS:
        continue
    row = {
        "path": path,
        "size_bytes": first["size"],
        "git_type": first["type"],
        "git_blob_sha_first": first["gitsha"],
        "branches_present": ";".join(present),
        "identical_across_branches": "yes" if len({per[b]["gitsha"] for b in present}) == 1 else "no",
        "presumed_role": guess_role(path),
        "sha256": "",
    }
    blob_variants = {}
    for b in present:
        blob_variants.setdefault(per[b]["gitsha"], []).append(b)
    need_sha = path.startswith(KEY_PREFIXES) and not path.startswith(SKIP_SHA256_PREFIX)
    if path in MIKTEX_HASH_KEYS:
        need_sha = True
    if need_sha:
        row["sha256"] = ";".join(f"{sha256_bytes(blob_bytes(s))}@{'+'.join(bs)}" for s, bs in blob_variants.items())
    inv_rows.append(row)

os.makedirs(os.path.join(OUT, "ls-tree"), exist_ok=True)
for b in BRANCHES:
    with open(os.path.join(OUT, "ls-tree", f"{b}.txt"), "w", encoding="utf-8") as f:
        f.write(git("-c", "core.quotepath=false", "ls-tree", "-r", "--long", snapshot[b]["sha"]))
with open(os.path.join(OUT, "branch-inventory.csv"), "w", newline="", encoding="utf-8-sig") as f:
    w = csv.DictWriter(f, fieldnames=list(inv_rows[0].keys()))
    w.writeheader()
    w.writerows(inv_rows)

# ---------------------------------------------------------------- input inventory
INPUT_ROLES = {"source-docx", "cache", "book-plan", "generated-latex", "generated-pdf",
               "user-config", "user-config-backup", "style-profiles", "font", "portable-miktex",
               "qa-report", "legacy-build-script", "local-ui-server", "local-ui", "npm-manifest",
               "npm-lockfile", "red-adapter", "red-engine"}
input_rows = []
for b in BRANCHES:
    for e in trees[b]:
        role = guess_role(e["path"])
        if role not in INPUT_ROLES or e["path"].startswith(("miktex/", "node_modules/")):
            continue
        input_rows.append({
            "branch": b,
            "path": e["path"],
            "role": role,
            "size_bytes": e["size"],
            "git_blob_sha": e["gitsha"],
        })
with open(os.path.join(OUT, "input-inventory.csv"), "w", newline="", encoding="utf-8-sig") as f:
    w = csv.DictWriter(f, fieldnames=["branch", "path", "role", "size_bytes", "git_blob_sha"])
    w.writeheader()
    w.writerows(input_rows)

# ---------------------------------------------------------------- secret review (names only)
PATTERNS = [
    ("github_pat", re.compile(r"github_pat_[A-Za-z0-9_]{6,}")),
    ("ghp_token", re.compile(r"ghp_[A-Za-z0-9]{20,}")),
    ("github_oauth", re.compile(r"gho_[A-Za-z0-9]{20,}")),
    ("openai_style_key", re.compile(r"sk-[A-Za-z0-9_-]{20,}")),
    ("aws_access_key", re.compile(r"AKIA[0-9A-Z]{16}")),
    ("private_key_block", re.compile(r"-----BEGIN (RSA |EC |OPENSSH |PGP )?PRIVATE KEY-----")),
    ("bearer_literal", re.compile(r"Bearer\s+[A-Za-z0-9._\-]{20,}")),
    ("secret_assignment", re.compile(
        r"(?i)(api[_\-]?key|apikey|secret|token|password|passwd|authorization)[\"']?\s*[:=]\s*['\"][^'\"\s]{8,}['\"]")),
    ("json_credential_field", re.compile(
        r"(?i)\"[a-z0-9_]*(?:api[_\-]?key|apikey|secret|token|password|passwd|credential)[a-z0-9_]*\"\s*:\s*\"([^\"]{8,})\"")),
    ("env_var_reference", re.compile(
        r"(?i)process\.env\.([A-Z0-9_]+)|os\.environ(?:\.get)?\(['\"]([A-Z0-9_]+)['\"]|getenv\(['\"]([A-Z0-9_]+)['\"]")),
]
secret_hits = []
env_refs = {}
revs = git("rev-list", "--all").split()
seen_blobs = {}
for rev in revs:
    for rec in git("-c", "core.quotepath=false", "ls-tree", "-r", rev).splitlines():
        meta, path = rec.split("\t", 1)
        mode, otype, osha = meta.split()
        if otype != "blob" or path.startswith(("miktex/", "node_modules/")):
            continue
        if not path.lower().endswith((".json", ".js", ".html", ".md", ".vbs", ".bat", ".tex", ".txt", ".cmd",
                                      ".ps1", ".yml", ".yaml", ".env", "")):
            continue
        if osha in seen_blobs:
            continue
        seen_blobs[osha] = path
        try:
            text = blob_bytes(osha).decode("utf-8", "replace")
        except Exception:
            continue
        for lineno, line in enumerate(text.splitlines(), 1):
            for name, rx in PATTERNS:
                if name == "env_var_reference":
                    for m in rx.finditer(line):
                        var = next(g for g in m.groups() if g)
                        env_refs.setdefault(var, set()).add(f"{path}@{rev[:8]}")
                    continue
                m = rx.search(line)
                if m:
                    # never write the value: only pattern name + length
                    carriers = [b for b in BRANCHES if any(e["gitsha"] == osha for e in trees[b])]
                    secret_hits.append({"rev": rev[:8], "path": path, "line": lineno, "pattern": name,
                                        "len": len(m.group(0)), "branches": "+".join(carriers) or "?"})

with open(os.path.join(OUT, "secret-review.md"), "w", encoding="utf-8") as f:
    f.write("# סקירת סודות — שמות ומיקומים בלבד (ללא ערכים)\n\n")
    f.write(f"נבדקו {len(revs)} קומיטים בכל הענפים; נסרקו {len(seen_blobs)} קבצי טקסט ייחודיים (למעט `miktex/` ו-`node_modules/`).\n\n")
    f.write("## התאמות חשודות\n\n")
    if not secret_hits:
        f.write("לא נמצאו התאמות לדפוסי סודות מוכרים.\n")
    else:
        f.write("| קומיט (ראשון) | קובץ | שורה | תבנית | אורך ההתאמה (תווים) | ענפים שבהם הקובץ באותה גרסה |\n|---|---|---|---|---|---|\n")
        for h in secret_hits:
            f.write(f"| {h['rev']} | `{h['path']}` | {h['line']} | {h['pattern']} | {h['len']} | {h['branches']} |\n")
        f.write("\n**ממצא:** שדה `geminiApiKey` בקובצי התצורה מכיל ערך שאינו ריק, בטקסט גלוי, בריפו ציבורי. "
                "הערך אינו מופיע במסמך זה. יש לשלול/להחליף את המפתח אצל הספק, להסירו מהקבצים במעקב ב-`2.0.0RED`, "
                "ולהעביר את השימוש למשתנה הסביבה `GEMINI_API_KEY` בלבד. ההיסטוריה של `main` ו-`2` אינה ניתנת לשינוי לפי התכנית, "
                "ולכן החשיפה בהיסטוריה נשארת עד להחלפת המפתח.\n")
    f.write("\n## הפניות למשתני סביבה (שם המשתנה בלבד)\n\n")
    if not env_refs:
        f.write("לא נמצאו הפניות למשתני סביבה.\n")
    else:
        f.write("| משתנה | היכן מופיע |\n|---|---|\n")
        for var in sorted(env_refs):
            locs = sorted(env_refs[var])
            files = sorted({l.split("@")[0] for l in locs})
            f.write(f"| `{var}` | {', '.join('`' + x + '`' for x in files)} |\n")

# ---------------------------------------------------------------- snapshot md
def count(role, b):
    return sum(1 for e in trees[b] if guess_role(e["path"]) == role)


md = []
md.append("# Stage 0 — Branch snapshot (read-only state at start of work)\n")
md.append(f"Generated (UTC): {datetime.now(timezone.utc).isoformat()}\n")
md.append("Remote: `https://github.com/SUGINACH/TorahTypeset.git` — all data below is read from git objects of a full clone.\n")
md.append("\n## Branches\n")
md.append("| Branch | Full SHA | Short | Commit time (UTC) | Subject | Files |\n|---|---|---|---|---|---|")
for b in BRANCHES:
    s = snapshot[b]
    md.append(f"| `{b}` | `{s['sha']}` | `{s['short']}` | {s['commit_time_utc']} | {s['subject']} | {len(trees[b])} |")
md.append("\n## Tags (local)\n")
md.append("```\n" + ("\n".join(tags) if tags else "(none)") + "\n```\n")
md.append("\n## `git ls-remote --heads --tags`\n")
md.append("```\n" + "\n".join(remotes) + "\n```\n")
md.append("\n## Files per branch by role\n")
md.append("| Role | main | 2 | 2.0.0RED | gh-pages |\n|---|---|---|---|---|")
roles = sorted({guess_role(p) for p in all_paths})
for r in roles:
    md.append(f"| {r} | {count(r, 'main')} | {count(r, '2')} | {count(r, '2.0.0RED')} | {count(r, 'gh-pages')} |")
md.append("\n## Key input/output facts\n")
def size(b, path):
    for e in trees[b]:
        if e["path"] == path:
            return e["size"]
    return None
facts = [
    ("input_docx present", "input_docx/"),
    ("book.tex", "book.tex"), ("book.pdf", "book.pdf"), ("book-plan.json", "book-plan.json"),
    ("proofread-cache.json", "proofread-cache.json"), ("section-notes-cache.json", "section-notes-cache.json"),
    ("style-profiles.json", "style-profiles.json"), ("ui-server.js", "ui-server.js"),
    ("red-renderer.js", "red-renderer.js"), ("miktex portable", "miktex/"),
]
md.append("| Item | main | 2 | 2.0.0RED | gh-pages |\n|---|---|---|---|---|")
for label, path in facts:
    cells = []
    for b in BRANCHES:
        if path.endswith("/"):
            n = sum(1 for e in trees[b] if e["path"].startswith(path))
            cells.append(f"{n} files" if n else "—")
        else:
            s = size(b, path)
            cells.append(f"{s} bytes" if s is not None else "—")
    md.append(f"| {label} | " + " | ".join(cells) + " |")
with open(os.path.join(OUT, "BRANCH_SNAPSHOT.md"), "w", encoding="utf-8") as f:
    f.write("\n".join(md) + "\n")

print(json.dumps({b: {"sha": snapshot[b]["sha"], "time": snapshot[b]["commit_time_utc"], "files": len(trees[b])} for b in BRANCHES}, indent=1))
print("inventory rows:", len(inv_rows), "| input rows:", len(input_rows), "| secret hits:", len(secret_hits), "| env refs:", sorted(env_refs))
print("tags:", tags)
