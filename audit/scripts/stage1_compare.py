#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
TorahTypeset 2.0.0RED recovery — Stage 1: systematic comparison main / 2 / 2.0.0RED.

Reads git objects + read-only worktrees (never modifies them) and writes:
  audit/FILE_PROVENANCE.csv
  audit/CONFIG_CATALOG.csv
  audit/LEGACY_MACRO_INVENTORY.csv
  audit/stage1_tables.md            (generated tables, merged into the comparison doc)
  audit/diffs/*.diff                (full diffs of key text files; secrets never written)

Usage: python stage1_compare.py <repo> <wt-main> <wt-2> <wt-red> <audit-out-dir>
"""
import csv
import difflib
import hashlib
import json
import os
import re
import subprocess
import sys
import unicodedata
from collections import Counter, OrderedDict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import tt_secrets as SECRETS  # noqa: E402

REPO, WT_MAIN, WT_2, WT_RED, OUT = sys.argv[1:6]
BRANCHES = ["main", "2", "2.0.0RED", "gh-pages"]
WT = {"main": WT_MAIN, "2": WT_2, "2.0.0RED": WT_RED}
# values that no output of this script may contain: the API key, the
# copyright footer of the config files and the hard-coded default of build.js
SECRETS_ALL = SECRETS.load_all([os.path.join(WT[b], "config.json") for b in ("main", "2", "2.0.0RED")],
                               [os.path.join(WT[b], "build.js") for b in ("main", "2", "2.0.0RED")])
SENSITIVE = re.compile(r"(?i)(api[_\-]?key|apikey|secret|token|password|passwd|credential)")
MASK = "<מוסתר: ערך לא ריק>"
VENDOR = ("miktex/", "node_modules/")


def git(*args, binary=False):
    r = subprocess.run(["git", "-C", REPO] + list(args), capture_output=True)
    if r.returncode != 0:
        raise RuntimeError(r.stderr.decode("utf-8", "replace"))
    return r.stdout if binary else r.stdout.decode("utf-8", "replace")


def sha256_file(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def mask(v):
    return MASK if v not in ("", None) else ""


def masked_json(path):
    d = json.load(open(path, encoding="utf-8"))
    return {k: (mask(v) if SENSITIVE.search(k) else v) for k, v in d.items()}


# ---------------------------------------------------------------- trees
trees = {}
for b in BRANCHES:
    sha = git("rev-parse", f"origin/{b}").strip()
    entries = {}
    for rec in git("-c", "core.quotepath=false", "ls-tree", "-r", "--long", sha).splitlines():
        meta, path = rec.split("\t", 1)
        mode, otype, osha, size = meta.split()
        entries[path] = {"mode": mode, "sha": osha, "size": int(size)}
    trees[b] = entries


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
    if name.startswith("index.html"):
        return "local-ui"
    if name == "red-renderer.js":
        return "red-adapter"
    if name.startswith("config"):
        return "user-config"
    if name == "book-plan.json":
        return "book-plan"
    if name in ("proofread-cache.json", "section-notes-cache.json"):
        return "cache"
    if name == "style-profiles.json":
        return "style-profiles"
    if name == "qa-report.json":
        return "qa-report"
    if name.endswith(".tex") or name.endswith(".tex.txt"):
        return "generated-latex"
    if name == "book.pdf":
        return "generated-pdf"
    if name in ("package.json", "package-lock.json"):
        return "npm-manifest"
    if name.lower().endswith((".bat", ".vbs")):
        return "launcher"
    if name == "README.md":
        return "readme"
    if name.endswith(".md"):
        return "plan-document"
    if low.endswith((".png", ".ico")):
        return "asset"
    return "other"


# ---------------------------------------------------------------- file provenance
KEY_PATHS = [
    "build.js", "build.js.bak", "build.js.bak2", "build.js.bak3", "build.js.bak4", "build.js.bak5", "build.js.bak6",
    "config.json", "config.personal.bak.json", "index.html", "index.html.bak3", "index.html.bak4", "ui-server.js",
    "book.tex", "\u200f\u200fbook.tex.TXT", "book.pdf", "book-plan.json", "proofread-cache.json",
    "section-notes-cache.json", "style-profiles.json", "qa-report.json", "package.json", "package-lock.json",
    "README.md", "red-renderer.js", "1.png", "app.ico", "open-app.vbs", "start-silent.vbs", "הפעל_תוכנה.bat",
    "TORAH_TYPESET_2_0_0RED_RECOVERY_PLAN_HE.md",
    "fonts/FbwLivorna (1).otf", "fonts/FbwLivornaBold (1).otf", "fonts/FrankRuhlLibre-Bold.ttf",
    "fonts/FrankRuhlLibre-Regular.ttf", "fonts/LivornaBold.ttf", "fonts/LivornaRegular.ttf", "fonts/desktop.ini",
]
DIR_ROWS = [("miktex/", "portable-miktex"), ("node_modules/", "npm-dependency"),
            ("red-engine/", "red-engine"), ("input_docx/", "source-docx")]


def commits_touching(branch, path):
    out = git("-c", "core.quotepath=false", "log", "--format=%H|%cI|%s", f"origin/{branch}", "--", path).strip()
    rows = [l.split("|", 2) for l in out.splitlines() if l]
    if not rows:
        return None, None
    first = rows[-1]
    last = rows[0]
    return first, last


prov_rows = []
blob_branches = {}
for b in BRANCHES:
    for p, e in trees[b].items():
        blob_branches.setdefault(e["sha"], []).append(b)

for path in KEY_PATHS:
    present = [b for b in BRANCHES if path in trees[b]]
    for b in BRANCHES:
        row = OrderedDict()
        row["path"] = path
        row["role"] = guess_role(path)
        row["branch"] = b
        if b not in present:
            row.update({"present": "no", "size_bytes": "", "git_blob_sha": "", "sha256": "",
                        "identical_blob_in_other_branches": "", "first_commit": "", "first_commit_time": "",
                        "last_commit": "", "last_commit_time": "", "last_commit_subject": ""})
            prov_rows.append(row)
            continue
        e = trees[b][path]
        full = os.path.join(WT.get(b, ""), path) if b in WT else None
        s = sha256_file(full) if full and os.path.isfile(full) else ""
        first, last = commits_touching(b, path)
        others = [x for x in blob_branches[e["sha"]] if x != b]
        row.update({
            "present": "yes", "size_bytes": e["size"], "git_blob_sha": e["sha"], "sha256": s,
            "identical_blob_in_other_branches": ";".join(others),
            "first_commit": first[0][:10] if first else "", "first_commit_time": first[1] if first else "",
            "last_commit": last[0][:10] if last else "", "last_commit_time": last[1] if last else "",
            "last_commit_subject": (last[2] if last else "")[:80],
        })
        prov_rows.append(row)

for d, role in DIR_ROWS:
    for b in BRANCHES:
        files = [p for p in trees[b] if p.startswith(d)]
        prov_rows.append(OrderedDict([
            ("path", d), ("role", role), ("branch", b),
            ("present", "yes" if files else "no"),
            ("size_bytes", sum(trees[b][p]["size"] for p in files)),
            ("git_blob_sha", f"({len(files)} files)"), ("sha256", "(see branch-inventory.csv)"),
            ("identical_blob_in_other_branches", ""),
            ("first_commit", ""), ("first_commit_time", ""), ("last_commit", ""), ("last_commit_time", ""),
            ("last_commit_subject", ""),
        ]))

with open(os.path.join(OUT, "FILE_PROVENANCE.csv"), "w", newline="", encoding="utf-8-sig") as f:
    w = csv.DictWriter(f, fieldnames=list(prov_rows[0].keys()))
    w.writeheader()
    w.writerows(prov_rows)

# ---------------------------------------------------------------- tree diff summary
def tree_diff(a, b):
    res = {"added": [], "removed": [], "modified": [], "identical": 0}
    for p in trees[b]:
        if p not in trees[a]:
            res["added"].append(p)
        elif trees[a][p]["sha"] != trees[b][p]["sha"]:
            res["modified"].append(p)
        else:
            res["identical"] += 1
    for p in trees[a]:
        if p not in trees[b]:
            res["removed"].append(p)
    return res


pairs = [("main", "2"), ("main", "2.0.0RED"), ("2", "2.0.0RED")]
tree_tables = {}
for a, b in pairs:
    d = tree_diff(a, b)
    tbl = {}
    for kind in ("added", "removed", "modified"):
        c = Counter(guess_role(p) for p in d[kind])
        for role, n in c.items():
            tbl.setdefault(role, {})[kind] = n
    tree_tables[(a, b)] = (tbl, d)

# ---------------------------------------------------------------- build.js analysis
def read(p):
    with open(p, encoding="utf-8-sig") as f:
        return f.read()


def default_config(src):
    m = re.search(r"const DEFAULT_CONFIG\s*=\s*(\{[\s\S]*?\n\});", src)
    if not m:
        return OrderedDict()
    out = OrderedDict()
    for line in m.group(1).splitlines()[1:]:
        mm = re.match(r"\s*([A-Za-z0-9_]+)\s*:\s*(.+?)\s*,?\s*(//.*)?$", line)
        if not mm:
            continue
        v = mm.group(2).strip()
        if re.fullmatch(r"'[^']*'|\"[^\"]*\"", v):
            val = v[1:-1]
        elif re.fullmatch(r"-?\d+(\.\d+)?", v):
            val = float(v) if "." in v else int(v)
        elif v in ("true", "false"):
            val = v == "true"
        else:
            val = v
        out[mm.group(1)] = val
    return out


def functions(src):
    """name -> (start_line, end_line, body) for top-level functions."""
    lines = src.splitlines()
    funcs = OrderedDict()
    cur = None
    for i, line in enumerate(lines):
        m = re.match(r"^(?:async\s+)?function\s+(\w+)\s*\(", line)
        if m:
            cur = m.group(1)
            funcs[cur] = [i, i]
        elif cur is not None:
            funcs[cur][1] = i
    return lines, funcs


def config_usage(src):
    """key -> {function: count} for config.<key> reads."""
    lines, funcs = functions(src)
    usage = {}
    for name, (a, b) in funcs.items():
        for line in lines[a:b + 1]:
            for m in re.finditer(r"\bconfig\.([A-Za-z0-9_]+)", line):
                usage.setdefault(m.group(1), Counter())[name] += 1
    # top-level (outside functions)
    inside = set()
    for a, b in funcs.values():
        inside.update(range(a, b + 1))
    for i, line in enumerate(lines):
        if i in inside:
            continue
        for m in re.finditer(r"\bconfig\.([A-Za-z0-9_]+)", line):
            usage.setdefault(m.group(1), Counter())["(top-level)"] += 1
    return usage, funcs


SRC = {b: read(os.path.join(WT[b], "build.js")) for b in ("main", "2", "2.0.0RED")}
DEF = {b: default_config(SRC[b]) for b in SRC}
USAGE, FUNCS = {}, {}
for b in SRC:
    USAGE[b], FUNCS[b] = config_usage(SRC[b])
RED_ADAPTER = read(os.path.join(WT_RED, "red-renderer.js"))
USAGE_ADAPTER, FUNCS_ADAPTER = config_usage(RED_ADAPTER)
UI_SERVER = read(os.path.join(WT_MAIN, "ui-server.js"))
USAGE_UI_SERVER, _ = config_usage(UI_SERVER)
INDEX_HTML = read(os.path.join(WT_MAIN, "index.html"))
CFG_FIELDS = sorted(set(re.findall(r"cfg[A-Z][A-Za-z0-9]*", INDEX_HTML)))
CFG_IDS = sorted(set(re.findall(r'id="(cfg[A-Za-z0-9]*)"', INDEX_HTML)))

# layout-ish functions in main/build.js: body contains TeX template material
LAYOUT_FUNCS = set()
for name, (a, b) in FUNCS["main"].items():
    body = "\n".join(SRC["main"].splitlines()[a:b + 1])
    if re.search(r"\\\\(?:newcommand|renewcommand|begin|fontsize|def|babelfont|usepackage|documentclass|fancyhead|setlength)|String\.raw`", body):
        LAYOUT_FUNCS.add(name)

CFG_FILES = {}
for b in ("main", "2", "2.0.0RED"):
    p = os.path.join(WT[b], "config.json")
    CFG_FILES[b] = masked_json(p) if os.path.exists(p) else {}
PERSONAL = {}
for b in ("main", "2.0.0RED"):
    p = os.path.join(WT[b], "config.personal.bak.json")
    PERSONAL[b] = masked_json(p) if os.path.exists(p) else {}
PROFILES = json.load(open(os.path.join(WT_MAIN, "style-profiles.json"), encoding="utf-8"))
PROFILE_KEYS = set()
for pr in PROFILES.get("profiles", []):
    for sect in ("bookInfo", "style"):
        PROFILE_KEYS.update((pr.get(sect) or {}).keys())


def fmt(v):
    if v is None:
        return ""
    if isinstance(v, bool):
        return "true" if v else "false"
    return str(v)


def field_of(key):
    """index.html field id for a config key: cfg + UpperCamel(key)."""
    cand = "cfg" + key[0].upper() + key[1:]
    return cand if cand in CFG_IDS or cand in CFG_FIELDS else ""


def json_default_status(val):
    if val == "":
        return ""
    return val


all_keys = []
for src in (DEF["main"], DEF["2"], DEF["2.0.0RED"], CFG_FILES["main"], CFG_FILES["2"], CFG_FILES["2.0.0RED"], PROFILE_KEYS):
    for k in src:
        if k not in all_keys:
            all_keys.append(k)

catalog_rows = []
for k in all_keys:
    d_main = DEF["main"].get(k, None)
    d_2 = DEF["2"].get(k, None)
    d_red = DEF["2.0.0RED"].get(k, None)
    in_main = k in DEF["main"]
    in_2 = k in DEF["2"]
    in_red = k in DEF["2.0.0RED"]
    defaults_identical = "n/a" if not (in_main or in_2 or in_red) else (
        "yes" if (in_main == in_2 == in_red and d_main == d_2 == d_red) else "no")
    use_main = USAGE["main"].get(k, Counter())
    use_red_build = USAGE["2.0.0RED"].get(k, Counter())
    use_adapter = USAGE_ADAPTER.get(k, Counter())
    layout_legacy = any(fn in LAYOUT_FUNCS for fn in use_main)
    field = field_of(k)
    if use_adapter:
        status = "adapter-mapped"
    elif use_red_build:
        status = "build-only" + (" (LEGACY-LAYOUT KEY NOT READ BY ADAPTER)" if layout_legacy and not in_red else "")
    else:
        status = "unreferenced-in-red"
    notes = []
    if k in PROFILE_KEYS:
        notes.append("in style profile 'personal_meat_tzori'")
    if k in PERSONAL["main"] or k in PERSONAL["2.0.0RED"]:
        notes.append("in config.personal.bak.json")
    if not (in_main or in_2 or in_red):
        notes.append("not a DEFAULT_CONFIG key in any branch (UI/profile only)")
    catalog_rows.append(OrderedDict([
        ("configKey", k),
        ("sensitive", "yes" if SENSITIVE.search(k) else ""),
        ("in_main_default", "yes" if in_main else "no"),
        ("in_branch2_default", "yes" if in_2 else "no"),
        ("in_red_build_default", "yes" if in_red else "no"),
        ("main_default", fmt(d_main)), ("branch2_default", fmt(d_2)), ("red_build_default", fmt(d_red)),
        ("defaults_identical", defaults_identical),
        ("main_config_value", fmt(CFG_FILES["main"].get(k))),
        ("branch2_config_value", fmt(CFG_FILES["2"].get(k))),
        ("red_config_value", fmt(CFG_FILES["2.0.0RED"].get(k))),
        ("ui_field_index_html", field),
        ("ui_server_refs", sum(USAGE_UI_SERVER.get(k, Counter()).values())),
        ("legacy_build_refs_main", sum(use_main.values())),
        ("legacy_functions_main", ";".join(f"{fn}:{n}" for fn, n in use_main.most_common())),
        ("layout_function_in_legacy", "yes" if layout_legacy else ("no" if use_main else "")),
        ("red_build_refs", sum(use_red_build.values())),
        ("red_adapter_refs", sum(use_adapter.values())),
        ("red_adapter_functions", ";".join(f"{fn}:{n}" for fn, n in use_adapter.most_common())),
        ("first_pass_status", status),
        ("notes", "; ".join(notes)),
    ]))

with open(os.path.join(OUT, "CONFIG_CATALOG.csv"), "w", newline="", encoding="utf-8-sig") as f:
    w = csv.DictWriter(f, fieldnames=list(catalog_rows[0].keys()))
    w.writeheader()
    # the default copyright footer (build.js:82) is a default value like any
    # other, but it is never reproduced in our documents — only masked
    secrets = SECRETS_ALL
    w.writerows({k: SECRETS.mask_text(str(v), secrets) for k, v in row.items()} for row in catalog_rows)


# ---------------------------------------------------------------- diffs (no secrets)
BOOK_TEX = {b: read(os.path.join(WT[b], "book.tex")) for b in ("main", "2")}  # saved legacy LaTeX (main, branch 2)
DIFF_DIR = os.path.join(OUT, "diffs")
os.makedirs(DIFF_DIR, exist_ok=True)


def save_diff(name, a_text, b_text, label_a, label_b):
    d = difflib.unified_diff(a_text.splitlines(), b_text.splitlines(), label_a, label_b, lineterm="", n=3)
    text = "\n".join(d)
    # a changed line of the builders can quote the copyright default: masked, like in every other output
    text = SECRETS.mask_text(text, SECRETS_ALL)
    with open(os.path.join(DIFF_DIR, name), "w", encoding="utf-8") as f:
        f.write(text if text else "(identical)\n")
    return text.count("\n+") , text.count("\n-")


def jtext(d):
    return [f"{k}: {json.dumps(v, ensure_ascii=False)}" for k, v in d.items()]


diff_stats = []
diff_stats.append(("build.js", "main", "2", *save_diff("build.js.main-vs-2.diff", SRC["main"], SRC["2"], "main/build.js", "2/build.js")))
diff_stats.append(("ui-server.js", "main", "2", *save_diff("ui-server.js.main-vs-2.diff", read(os.path.join(WT_MAIN, "ui-server.js")), read(os.path.join(WT_2, "ui-server.js")), "main/ui-server.js", "2/ui-server.js")))
diff_stats.append(("index.html", "main", "2", *save_diff("index.html.main-vs-2.diff", read(os.path.join(WT_MAIN, "index.html")), read(os.path.join(WT_2, "index.html")), "main/index.html", "2/index.html")))
diff_stats.append(("book.tex", "main", "2", *save_diff("book.tex.main-vs-2.diff", BOOK_TEX["main"], BOOK_TEX["2"], "main/book.tex", "2/book.tex")))
diff_stats.append(("package.json", "main", "2", *save_diff("package.json.main-vs-2.diff", read(os.path.join(WT_MAIN, "package.json")), read(os.path.join(WT_2, "package.json")), "main/package.json", "2/package.json")))
diff_stats.append(("config.json (masked)", "main", "2", *save_diff("config.json.masked.main-vs-2.diff", "\n".join(jtext(CFG_FILES["main"])), "\n".join(jtext(CFG_FILES["2"])), "main/config.json (secrets masked)", "2/config.json (secrets masked)")))
diff_stats.append(("package.json", "main", "2.0.0RED", *save_diff("package.json.main-vs-2.0.0RED.diff", read(os.path.join(WT_MAIN, "package.json")), read(os.path.join(WT_RED, "package.json")), "main/package.json", "2.0.0RED/package.json")))
diff_stats.append(("config.personal.bak.json (masked)", "main", "2.0.0RED", *save_diff("config.personal.bak.json.masked.main-vs-2.0.0RED.diff", "\n".join(jtext(PERSONAL["main"])), "\n".join(jtext(PERSONAL["2.0.0RED"])), "main/config.personal.bak.json (masked)", "2.0.0RED/config.personal.bak.json (masked)")))
diff_stats.append(("qa-report.json", "main", "2.0.0RED", *save_diff("qa-report.json.main-vs-2.0.0RED.diff", read(os.path.join(WT_MAIN, "qa-report.json")), read(os.path.join(WT_RED, "qa-report.json")), "main/qa-report.json", "2.0.0RED/qa-report.json")))
diff_stats.append(("README.md", "main", "2.0.0RED", *save_diff("README.md.main-vs-2.0.0RED.diff", read(os.path.join(WT_MAIN, "README.md")), read(os.path.join(WT_RED, "README.md")), "main/README.md", "2.0.0RED/README.md")))
# remove empty diff files produced by the exploratory diff -u run (identical files)
for fn in ("ui-server.js.main-vs-2.0.0RED.diff", "index.html.main-vs-2.0.0RED.diff"):
    p = os.path.join(DIFF_DIR, fn)
    if os.path.exists(p) and os.path.getsize(p) == 0:
        with open(p, "w", encoding="utf-8") as f:
            f.write("(identical files — main and 2.0.0RED)\n")
# main vs RED build.js diff is produced with GNU diff (kept); add identical markers

# ---------------------------------------------------------------- isSubheadPar copy check
def func_body(src, name):
    lines, funcs = functions(src)
    if name not in funcs:
        return ""
    a, b = funcs[name]
    return "\n".join(lines[a:b + 1])


sub_a = func_body(SRC["main"], "isSubheadPar")
sub_b = func_body(RED_ADAPTER, "isSubheadPar")
sub_same = sub_a.strip() == sub_b.strip()
save_diff("isSubheadPar.main-vs-red-renderer.diff", sub_a, sub_b, "main/build.js isSubheadPar", "red-renderer.js isSubheadPar")

# ---------------------------------------------------------------- corpus facts
def norm_name(s):
    """שם קובץ מנורמל להתאמת קורפוס: NFKC, ללא סימני כיוון, ללא סיומת .docx, גרשיים אחידים."""
    s = unicodedata.normalize("NFKC", s)
    for ch in ("\u200f", "\u200e", "\u061c", "\u200b"):
        s = s.replace(ch, "")
    s = re.sub(r"\.docx$", "", s, flags=re.I)
    for a, b in (("״", '"'), ("″", '"'), ("''", '"'), ("׳", "'"), ("’", "'"), ("‘", "'")):
        s = s.replace(a, b)
    return re.sub(r"\s+", " ", s).strip()


def json_len(p):
    try:
        return len(json.load(open(p, encoding="utf-8")))
    except Exception:
        return None


docx = sorted(p[len("input_docx/"):] for p in trees["2.0.0RED"] if p.startswith("input_docx/") and p.lower().endswith(".docx"))
plan_main = json.load(open(os.path.join(WT_MAIN, "book-plan.json"), encoding="utf-8"))
plan_2 = json.load(open(os.path.join(WT_2, "book-plan.json"), encoding="utf-8"))
proof_main = json.load(open(os.path.join(WT_MAIN, "proofread-cache.json"), encoding="utf-8"))
proof_2 = json.load(open(os.path.join(WT_2, "proofread-cache.json"), encoding="utf-8"))
notes_main = json.load(open(os.path.join(WT_MAIN, "section-notes-cache.json"), encoding="utf-8"))
docx_set, plan_set, proof_set = set(docx), set(plan_main), set(proof_main)
qa_main = json.load(open(os.path.join(WT_MAIN, "qa-report.json"), encoding="utf-8"))
qa_red = json.load(open(os.path.join(WT_RED, "qa-report.json"), encoding="utf-8"))
tex_counts = {
    b: {
        "simanheader": len(re.findall(r"^\\simanheader", BOOK_TEX[b], re.M)),
        "torahpart": len(re.findall(r"^\\torahpart", BOOK_TEX[b], re.M)),
        "torahhalacha": len(re.findall(r"^\\torahhalacha", BOOK_TEX[b], re.M)),
        "torahsidemark": len(re.findall(r"\\torahsidemark\{", BOOK_TEX[b])),
        "torahsubhead": len(re.findall(r"^\\torahsubhead", BOOK_TEX[b], re.M)),
        "torahpar": len(re.findall(r"^\\torahpar", BOOK_TEX[b], re.M)),
        "torahshortpar": len(re.findall(r"^\\torahshortpar", BOOK_TEX[b], re.M)),
        "torahfrontsection": len(re.findall(r"\\torahfrontsection\{", BOOK_TEX[b])),
        "footnote_cmds": len(re.findall(r"\\footnote\{", BOOK_TEX[b])),
        "torahfn": len(re.findall(r"\\torahfn\{", BOOK_TEX[b])),
    } for b in BOOK_TEX
}

# ---------------------------------------------------------------- tables markdown
L = []
L.append("### עצי קבצים — השוואה בין ענפים (ללא פירוט עצי ספקיים)\n")
L.append("| זוג ענפים | תפקיד | נוספו | הוסרו | שונו | זהים |")
L.append("|---|---|---|---|---|---|")
for (a, b), (tbl, d) in tree_tables.items():
    roles = sorted({r for t in tbl.values() for r in t} | {"legacy-build-script", "red-engine", "source-docx", "generated-latex", "generated-pdf"})
    for r in roles:
        t = tbl.get(r, {})
        if r in VENDOR:
            continue
        L.append(f"| `{a}` → `{b}` | {r} | {t.get('added', 0)} | {t.get('removed', 0)} | {t.get('modified', 0)} | — |")
L.append("\n**קבצים בלי ספקי צד שהשתנו בין `main` ל-`2.0.0RED` (קבצי `input_docx/` מסוכמים; הרשימה המלאה ב-`audit/input-inventory.csv`):**\n")
L.append("| מצב | קובץ | תפקיד |")
L.append("|---|---|---|")
d = tree_tables[("main", "2.0.0RED")][1]
for kind in ("added", "removed", "modified"):
    docx_n = 0
    for p in sorted(d[kind]):
        if p.startswith(VENDOR):
            continue
        if p.startswith("input_docx/"):
            docx_n += 1
            continue
        L.append(f"| {kind} | `{p}` | {guess_role(p)} |")
    if docx_n:
        L.append(f"| {kind} | `input_docx/` ({docx_n} קבצים) | source-docx |")
L.append("\n**קבצים בלי ספקי צד שהשתנו בין `main` ל-`2`:**\n")
L.append("| מצב | קובץ | תפקיד |")
L.append("|---|---|---|")
d = tree_tables[("main", "2")][1]
for kind in ("added", "removed", "modified"):
    for p in sorted(d[kind]):
        if p.startswith(VENDOR):
            continue
        L.append(f"| {kind} | `{p}` | {guess_role(p)} |")

L.append("\n### פונקציות ב-`build.js` לפי ענף\n")
fm, f2, fr = set(FUNCS["main"]), set(FUNCS["2"]), set(FUNCS["2.0.0RED"])
L.append(f"- פונקציות ב-`main`: {len(fm)}; ב-`2`: {len(f2)}; ב-`2.0.0RED`: {len(fr)}.")
L.append(f"- ב-`main` ולא ב-`2` ({len(fm - f2)}): " + ", ".join(f"`{x}`" for x in sorted(fm - f2)))
L.append(f"- ב-`2` ולא ב-`main` ({len(f2 - fm)}): " + ", ".join(f"`{x}`" for x in sorted(f2 - fm)))
L.append(f"- הוסרו במעבר `main` → `2.0.0RED` ({len(fm - fr)}): " + ", ".join(f"`{x}`" for x in sorted(fm - fr)))
L.append(f"- נוספו ב-`2.0.0RED` ({len(fr - fm)}): " + ", ".join(f"`{x}`" for x in sorted(fr - fm)))
L.append(f"- פונקציות העימוד (LaTeX) ב-`main/build.js`: {len(LAYOUT_FUNCS)}: " + ", ".join(f"`{x}`" for x in sorted(LAYOUT_FUNCS)))

L.append("\n### תצורה — ספירות מפתחות\n")
L.append(f"| מקור | מספר מפתחות |")
L.append("|---|---|")
L.append(f"| `DEFAULT_CONFIG` ב-`main/build.js` | {len(DEF['main'])} |")
L.append(f"| `DEFAULT_CONFIG` ב-`2/build.js` | {len(DEF['2'])} |")
L.append(f"| `DEFAULT_CONFIG` ב-`2.0.0RED/build.js` | {len(DEF['2.0.0RED'])} |")
L.append(f"| `main/config.json` | {len(CFG_FILES['main'])} |")
L.append(f"| `2/config.json` | {len(CFG_FILES['2'])} |")
L.append(f"| `2.0.0RED/config.json` | {len(CFG_FILES['2.0.0RED'])} |")
L.append(f"| שדות `cfg…` ב-`index.html` (זהה ב-`main` וב-`2.0.0RED`) | {len(CFG_IDS)} |")
L.append(f"| `2/index.html` — שדות `cfg…` | {len(set(re.findall(r'cfg[A-Z][A-Za-z0-9]*', read(os.path.join(WT_2, 'index.html')))))} |")
L.append(f"| מפתחות בפרופיל `personal_meat_tzori` (style-profiles.json) | {len(PROFILE_KEYS)} |")
L.append(f"| מפתחות מאוחדים בקטלוג | {len(all_keys)} |")
st = Counter(r["first_pass_status"].split(" ")[0] for r in catalog_rows)
L.append(f"\nמצב מעבר ראשון (מכני): " + ", ".join(f"{k}: {v}" for k, v in st.most_common()))

L.append("\n### מפתחות עימוד מהקוד הישן שאינם נקראים כלל במתאם RED (מעבר ראשון)\n")
L.append("| מפתח | ברירת מחדל ב-main | ערך ב-config של main | פונקציות ב-main/build.js | נקרא ב-build.js של RED |")
L.append("|---|---|---|---|---|")
for r in catalog_rows:
    if r["layout_function_in_legacy"] == "yes" and r["red_adapter_refs"] == 0:
        L.append(f"| `{r['configKey']}` | {r['main_default']} | {r['main_config_value']} | {r['legacy_functions_main'][:120]} | {r['red_build_refs']} |")

L.append("\n### קבצים ותצורות — טבלת מקור (תקציר)\n")
L.append("| קובץ | main | 2 | 2.0.0RED |")
L.append("|---|---|---|---|")
for path in KEY_PATHS:
    cells = []
    for b in BRANCHES[:3]:
        e = trees[b].get(path)
        cells.append(f"{e['size']:,} B" if e else "—")
    L.append(f"| `{path}` | " + " | ".join(cells) + " |")

L.append("\n### גופנים (שמות פנימיים מטבלאות הגופן)\n")
L.append("| קובץ | family (nameID 1 / 16) | subfamily | סוג קווי מתאר | גליפים | unitsPerEm | SHA-256 (12 ראשונות) |")
L.append("|---|---|---|---|---|---|---|")
try:
    from fontTools.ttLib import TTFont
    for fn in sorted(p for p in trees["main"] if p.startswith("fonts/") and p.lower().endswith((".ttf", ".otf"))):
        full = os.path.join(WT_MAIN, fn)
        f = TTFont(full, lazy=True)
        nm = f["name"]
        fam = nm.getDebugName(1) or ""
        fam16 = nm.getDebugName(16) or ""
        sub = nm.getDebugName(2) or ""
        sub17 = nm.getDebugName(17) or ""
        outlines = "CFF (OpenType/PostScript)" if "CFF " in f else "TrueType (glyf)"
        ng = f["maxp"].numGlyphs
        upm = f["head"].unitsPerEm
        L.append(f"| `{fn}` | {fam} / {fam16} | {sub} / {sub17} | {outlines} | {ng} | {upm} | {sha256_file(full)[:12]}… |")
        f.close()
except Exception as e:  # pragma: no cover
    L.append(f"| (fontTools failed: {e}) | | | | | | |")

L.append("\n### מצבי הקורפוס (תוכן) לפי ענף/תוצר\n")
L.append("| מקור | מספר סימנים/קבצים | הערות |")
L.append("|---|---|---|")
L.append(f"| `main/book.tex` (נבנה 30.11.2026) | {tex_counts['main']['simanheader']} סימנים, {tex_counts['main']['torahhalacha']} הלכות, {tex_counts['main']['torahpart']} חלק | גופן `FbwLivorna (1).otf`; {tex_counts['main']['footnote_cmds']} פקודות `\\footnote` בגוף; {tex_counts['main']['torahsidemark']} סימני צד; {tex_counts['main']['torahsubhead']} כותרות משנה |")
L.append(f"| `main/book.pdf` | 251 עמודים | Producer LuaTeX-1.24.0; גופנים FontbitLivorna + FontbitLivorna-Bold (subset) |")
L.append(f"| `2/book.tex` | {tex_counts['2']['simanheader']} סימנים | גופן `LivornaRegular.ttf`; {tex_counts['2']['footnote_cmds']} פקודות `\\footnote` |")
L.append(f"| `2/book.pdf` | 14 עמודים | גופנים Livorna + Livorna-Bold (subset) |")
L.append(f"| `main/book-plan.json` | {len(plan_main)} סיווגים ({Counter(v.get('docType', '(none)') for v in plan_main.values()).get('shut', 0)} שו\"ת, {Counter(v.get('docType', '(none)') for v in plan_main.values()).get('hakdama', 0)} הקדמות) | סיווג שמור, ללא קבצי DOCX בענף |")
L.append(f"| `main/proofread-cache.json` | {len(proof_main)} רשומות | {len(set(proof_main) & plan_set)} מתוכן בתוכנית הספר |")
L.append(f"| `main/section-notes-cache.json` | {json_len(os.path.join(WT_MAIN, 'section-notes-cache.json'))} רשומות | ציוני צד |")
L.append(f"| `2/book-plan.json` | {len(plan_2)} סיווגים | תת-קבוצה של main: {len(set(plan_2) & plan_set)} מתוך {len(plan_2)} |")
L.append(f"| `2/proofread-cache.json` | {len(proof_2)} רשומות | תת-קבוצה של main: {len(set(proof_2) & proof_set)} מתוך {len(proof_2)} |")
L.append(f"| `2.0.0RED/input_docx` | {len(docx)} קובצי DOCX | {len(docx_set & plan_set)} מתוכם מופיעים ב-`book-plan.json` של main; {len(docx_set & proof_set)} ב-`proofread-cache.json` של main; {len(docx_set - plan_set)} אינם בתוכנית; {len(plan_set - docx_set)} סיווגים ללא קובץ |")


L.append("")
L.append("| `2.0.0RED/input_docx` — התאמה לפי שם קובץ מדויק | " + f"{len(docx_set & plan_set)} מתוך {len(docx)} ב-plan של main; {len(docx_set & proof_set)} ב-proofread-cache של main" + " |")
docx_n = {norm_name(x) for x in docx}
plan_n = {norm_name(x) for x in plan_main}
proof_n = {norm_name(x) for x in proof_main}
L.append("| `2.0.0RED/input_docx` — התאמה לאחר נרמול שמות (NFKC, הסרת סימני כיוון וסיומת .docx, איחוד גרשיים) | "
         f"{len(docx_n & plan_n)} ב-plan; {len(docx_n & proof_n)} ב-proofread-cache; {len(docx_n - plan_n)} קבצים שאינם ב-plan; "
         f"{len(plan_n - docx_n)} סיווגים ב-plan ללא קובץ; {len(proof_n - docx_n)} רשומות הגהה ללא קובץ |")
L.append(f"| `2.0.0RED/qa-report.json` (generatedAt {qa_red.get('generatedAt')} — לפני הוספת קובצי ה-DOCX לענף) | totalFiles={qa_red.get('totalFiles')}, totalSimanim={qa_red.get('totalSimanim')}, totalPages={qa_red.get('totalPages')}; ה-PDF של RED בענף נבנה מ-{qa_red.get('totalFiles')} קבצים שהיו בתיקייה בעת הבנייה ולא מ-528 הקבצים שנוספו אחר כך |")

L.append("")
L.append("### `qa-report.json` — השוואת שדות: main (2026-11-30) מול 2.0.0RED (2026-12-13)")
L.append("")
L.append("| key | main | 2.0.0RED |")
L.append("|---|---|---|")
for k in sorted(set(qa_main) | set(qa_red)):
    vm, vr = qa_main.get(k), qa_red.get(k)
    if k not in qa_main:
        fm, fr = "(חסר ב-main)", repr(vr)
    elif k not in qa_red:
        fm, fr = repr(vm), "(חסר ב-2.0.0RED)"
    else:
        fm = f"{type(vm).__name__}[{len(vm)}]" if isinstance(vm, (list, dict)) else repr(vm)
        fr = f"{type(vr).__name__}[{len(vr)}]" if isinstance(vr, (list, dict)) else repr(vr)
    L.append(f"| `{k}` | {fm} | {fr} |")

with open(os.path.join(OUT, "stage1_tables.md"), "w", encoding="-utf-8" if False else "utf-8") as f:
    f.write(SECRETS.mask_text("\n".join(L) + "\n", secrets))

print(json.dumps({
    "provenance_rows": len(prov_rows), "config_keys": len(all_keys),
    "first_pass_status": dict(st), "isSubheadPar_identical": sub_same,
    "layout_functions_main": len(LAYOUT_FUNCS), "diff_stats": diff_stats,
}, ensure_ascii=False, indent=1))
