#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
TorahTypeset 2.0.0RED recovery — Stage 1: audit/LEGACY_MACRO_INVENTORY.csv
(evidence-based rewrite; the first mechanical pass under-counted usage).

What is inventoried
  1. every LaTeX macro / environment / counter / length / font family defined by
     the legacy builders (main/build.js, 2/build.js) — both String.raw templates
     (single backslash) and escaped JS strings (double backslash) are handled;
  2. every control sequence and environment used in the saved book.tex bodies
     (text after \\begin{document}) of main and branch 2, with counts;
  3. for commands not defined by the builder: which TeX file that was actually
     loaded by the legacy compile (book.run2.log) defines them, i.e. the package
     that supplies the behaviour RED has to reproduce;
  4. first-pass RED representation + number of literal references in
     red-renderer.js and 2.0.0RED/build.js.

Usage:
  stage1_macro_inventory.py <wt-main> <wt-2> <wt-red> <audit-out> <texmf-dist> <legacy-book.run2.log>
"""
import csv
import os
import re
import sys
from collections import Counter, OrderedDict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import tt_secrets as SECRETS  # noqa: E402

WT_MAIN, WT_2, WT_RED, OUT, TEXDIST, LOG = sys.argv[1:7]


def read(p):
    with open(p, encoding="utf-8", errors="replace") as f:
        return f.read()


def strip_tex_comments(text):
    out = []
    for line in text.splitlines():
        m = re.search(r"(?<!\\)%", line)
        out.append(line[:m.start()] if m else line)
    return "\n".join(out)


B = r"\\{1,2}"  # one backslash (String.raw / .tex) or two (escaped JS string)
DEF_KEYWORD = (r"(?:(?:re)?newcommand|providecommand|DeclareRobustCommand|DeclareMathOperator|"
               r"NewDocumentCommand|NewExpandableDocumentCommand|def|gdef|edef|xdef)\*?")
RX_DEF_CMD = re.compile(B + DEF_KEYWORD + r"\s*\{?\s*" + B + r"([A-Za-z@]+)\s*\}?\s*(?:\[(\d+)\])?")
RX_DEF_ENV = re.compile(B + r"(?:re)?newenvironment\s*\{\s*([A-Za-z@*]+)\s*\}")
RX_DEF_OTHER = [
    ("counter", re.compile(B + r"newcounter\s*\{\s*([A-Za-z@]+)\s*\}")),
    ("length", re.compile(B + r"newlength\s*\{\s*" + B + r"([A-Za-z@]+)\s*\}")),
    ("savebox", re.compile(B + r"newsavebox\s*\{\s*" + B + r"([A-Za-z@]+)\s*\}")),
    ("newif", re.compile(B + r"newif\s*\\{1,2}if([A-Za-z@]+)")),
    ("count-register", re.compile(B + r"newcount\s*\{?\s*" + B + r"([A-Za-z@]+)")),
    ("dimen-register", re.compile(B + r"new(?:dimen|skip)\s*\{?\s*" + B + r"([A-Za-z@]+)")),
    ("babelfont-family", re.compile(B + r"babelfont\s*(?:\[[^\]]*\]\s*)?\{\s*([a-z]+)\s*\}")),
]
RX_TEX_DEF = re.compile(
    r"\\(?:(?:re)?newcommand\*?|providecommand\*?|DeclareRobustCommand\*?|DeclareMathOperator\*?|"
    r"DeclareMathSymbol|DeclareMathAlphabet|DeclareTextFontCommand|DeclareTextCommand|NewDocumentCommand|NewExpandableDocumentCommand|def|gdef|edef|xdef|let|newenvironment|newcounter|newlength|"
    r"newcount|newdimen|newskip|newbox|newtoks|"
    r"newif|font|newfont)\\?\s*\{?\s*\\?([A-Za-z@]+)")
RX_RAW_SPAN = re.compile(r"String\.raw`([^`]*)`", re.S)
RX_LUA_FUNC = re.compile(r"\bfunction\s+([A-Za-z_][A-Za-z0-9_]*)\s*\(")

# TeX / LuaTeX primitives (not defined in any .sty/.cls/.ltx file)
PRIMITIVES = set("""
par hbox vbox unhbox unvbox setbox wd ht dp copy box lastbox unKern unkern unpenalty lastpenalty lastskip
lastkern kern hskip vskip hglue vglue penalty relax noindent leavevmode ignorespaces unhbox
the csname endcsname string detokenize unexpanded expandafter noexpand ifx ifdim ifnum iftrue iffalse
else fi loop iterate repeat global long outer protected edef gdef xdef def input endinput show showthe
typeout message errmessage errhelp jobname mark vsplit null strut hsize vsize newcount newdimen newskip
newbox newtoks count dimen skip toks chardef mathchardef catcode lowercase uppercase scantokens
directlua latelua savepos pdfextension formattedprint pdfvariable pdfuniformdeviate pdfnormaldeviate
pdfgetoptionalcount pdfgetoptionaldimen pdffilesize pdffilemoddate pdffiledump pdfmdfivesum
pdftexrevision pdftexversion pdfcreationdate pdffontname pdffontobjnum pdfxformname pdfpageref
hpack vpack movebox raise lower leader leaders cleaders xleaders shipout
plainoutput scaledtracingstats tracinglostchars tracingparagraphs
if advance begingroup endgroup hfill vfill hss kern hrule vrule dimexpr numexpr lastxpos lastypos
textdir pardir bodydir pagerightoffset pagebottomoffset pagedirection
""".split())
# parameters/registers created by plain TeX (part of the format, no .sty file)
PLAIN_TEX = set("""
textwidth textheight parskip parindent baselineskip clubpenalty widowpenalty displaywidowpenalty
columnsep columnwidth emergencystretch tolerance leftskip rightskip parfillskip hangindent hangafter
paperwidth paperheight lineparindent parshape
""".split())


def collapse(s, n=170):
    s = re.sub(r"\s+", " ", s).strip()
    return s if len(s) <= n else s[: n - 1] + "…"


def builder_defs(src):
    """all LaTeX objects defined by a build.js (JS text)"""
    defs = OrderedDict()
    for m in RX_DEF_CMD.finditer(src):
        d = defs.setdefault(m.group(1), {"kind": "macro", "nargs": "", "head": "", "count": 0})
        d["nargs"] = d["nargs"] or (m.group(2) or "")
        d["head"] = d["head"] or collapse(src[m.start(): m.start() + 400])
        d["count"] += 1
    for m in RX_DEF_ENV.finditer(src):
        defs.setdefault(m.group(1), {"kind": "environment", "nargs": "", "head": collapse(src[m.start(): m.start() + 300]), "count": 1})
    for kind, rx in RX_DEF_OTHER:
        for m in rx.finditer(src):
            defs.setdefault(m.group(1), {"kind": kind, "nargs": "", "head": collapse(src[m.start(): m.start() + 300]), "count": 1})
    for raw in RX_RAW_SPAN.finditer(src):
        if "directlua" not in raw.group(1) and "luacode" not in raw.group(1):
            continue
        for m in RX_LUA_FUNC.finditer(raw.group(1)):
            defs.setdefault(m.group(1), {"kind": "lua-function (inside directlua/luacode in preamble)", "nargs": "",
                                         "head": collapse(raw.group(1)[m.start(): m.start() + 120]), "count": 1})
    return defs


def tex_usage(src):
    pre, _, body = src.partition("\\begin{document}")
    pre, body = strip_tex_comments(pre), strip_tex_comments(body)
    cs_body = Counter(re.findall(r"\\([A-Za-z@]+)", body))
    cs_pre = Counter(re.findall(r"\\([A-Za-z@]+)", pre))
    for cs in (cs_body, cs_pre):
        cs.pop("begin", None)
        cs.pop("end", None)
    env_body = Counter(re.findall(r"\\begin\{([^}]+)\}", body))
    env_pre = Counter(re.findall(r"\\begin\{([^}]+)\}", pre))
    dbl = len(re.findall(r"\\\\(?![A-Za-z@])", body))
    return {"cs_body": cs_body, "cs_pre": cs_pre, "env_body": env_body, "env_pre": env_pre, "double_backslash_body": dbl}


def loaded_tex_files(log_text):
    files = set(re.findall(r"\((/[^()\s]+?\.(?:sty|cls|def|ltx|tex|cfg|ldf))", log_text))
    kernel = os.path.join(TEXDIST, "tex", "latex", "base", "latex.ltx")
    if os.path.exists(kernel):
        files.add(kernel)
    # fontmath.ltx is loaded while the format is built (not listed in the run log)
    fontmath = os.path.join(TEXDIST, "tex", "latex", "base", "fontmath.ltx")
    if os.path.exists(fontmath):
        files.add(fontmath)
    return sorted(files)


def provider_index(files):
    idx = {}

    def remember(name, label):
        idx.setdefault(name, label)

    def prio(path):
        base_ = os.path.basename(path)
        # kernel first: textbf, label, centering are kernel macros even though packages re-declare them
        return (0 if base_ == "latex.ltx" else 1 if base_ == "fontmath.ltx" else 2 if base_.endswith(".cls") else 3, path)

    for path in sorted(files, key=prio):
        try:
            text = strip_tex_comments(read(path))
        except Exception:
            continue
        label = os.path.basename(path)
        if label == "latex.ltx":
            label = "latex.ltx (LaTeX kernel)"
        for m in RX_TEX_DEF.finditer(text):
            remember(m.group(1), label)
    return idx


SRC = {
    "main": read(os.path.join(WT_MAIN, "build.js")),
    "2": read(os.path.join(WT_2, "build.js")),
    "2.0.0RED": read(os.path.join(WT_RED, "build.js")),
}
ADAPTER = read(os.path.join(WT_RED, "red-renderer.js"))
DEFS = {b: builder_defs(SRC[b]) for b in ("main", "2")}
BOOK_TEX = {b: read(os.path.join(wt, "book.tex")) for b, wt in (("main", WT_MAIN), ("2", WT_2))}
USE = {b: tex_usage(BOOK_TEX[b]) for b in BOOK_TEX}
FILES = loaded_tex_files(read(LOG))
PROVIDER = provider_index(FILES)

RED_REPRESENTATION = {
    # builder macros that the adapter re-emits as RED source lines
    "simanheader": "כותרת 2 - [שאלה: ]<question> line (buildRedSource)",
    "torahpart": "כותרת 1 - <part> - <first halacha> line",
    "torahhalacha": "כותרת 3 - <halacha> line",
    "torahsubhead": "כותרת 5 - … line",
    "torahsidemark": "כותרת 7 - … line (margin-note mode; suppressed under 140 chars since previous note unless manual)",
    "torahinlinetag": "כותרת 6 - … line (inline-note mode)",
    "torahornament": "post-layout vector ornament in decorateTorah (no reserved space; skipped when near page bottom)",
    "torahfrontsection": "כותרת 0 - <title> line (only haskamot are emitted; other front matter is dropped)",
    "torahfrontpar": "body line",
    "torahfrontmidhead": "כותרת 5 - … line",
    "torahprosepar": "body line",
    "torahpar": "body line; window via engine first-word-mode (windowLines NOT passed)",
    "torahshortpar": "body line (no window)",
    "torahfn": "note delimiters ⟦…⟧ (latexToRedLine)",
    "footnote": "note delimiters ⟦…⟧ (latexToRedLine)",
    "textbf": "inline font range <TorahBold>…</> (latexToRedLine)",
    "tparen": "unwrapped to plain text — no smaller-paren span",
    "textit": "plain text (style dropped)",
    "emph": "plain text (style dropped)",
    "textsl": "plain text (style dropped)",
    "texttt": "plain text (style dropped)",
    "label": "dropped (anchors are not text)",
    "pageref": "index entries rebuilt from collectSimanFolios (positional)",
    "ref": "dropped",
    "hebgem": "hebrewNumeral() in adapter",
    "hebgemg": "hebrewNumeral() in adapter",
    "setHalachaTab": "NOT MAPPED (edgeTabs has no adapter mapping)",
    "torahheadingfont": "implicit (font family TorahHead chosen by adapter)",
    "multicols": "engine column flow ('balance-chapter-end'); no explicit block in RED source",
    "columnseprulecolor": "columnRuleWidthPt NOT MAPPED in adapter",
    "footnoterule": "engine footnote separator ('footnote-separator-rule')",
    "tocpart": "engine TOC generated from headings (no TOC lines in RED source)",
    "tochalacha": "engine TOC generated from headings",
    "tocsiman": "engine TOC generated from headings",
    "vspace": "no vertical-space line in RED source (dropped)",
    "hspace": "no horizontal-space line in RED source (dropped)",
    "needspace": "no keep-with-next space in RED source (dropped)",
    "newline": "dropped (whitespace collapsed)",
    "centering": "dropped (heading modes decide alignment)",
    "color": "NOT MAPPED in adapter (text colour)",
    "textcolor": "NOT MAPPED in adapter (text colour)",
    "rule": "NOT MAPPED in adapter",
}


def red_refs(name):
    rx = re.compile(r"\\{1,2}" + re.escape(name) + r"(?![A-Za-z@])")
    return len(rx.findall(ADAPTER)), len(rx.findall(SRC["2.0.0RED"]))


rows = OrderedDict()


def row(kind, name):
    return rows.setdefault(name, OrderedDict([
        ("kind", kind), ("name", name), ("nargs", ""),
        ("defined_in_main_build_js", ""), ("defined_in_branch2_build_js", ""),
        ("definition_head_main", ""),
        ("used_in_main_book_tex_body", 0), ("used_in_main_book_tex_preamble", 0),
        ("used_in_branch2_book_tex_body", 0),
        ("defined_by_loaded_tex_file", ""),
        ("first_pass_red_representation", ""),
        ("red_adapter_source_refs", 0), ("red_build_js_source_refs", 0),
    ]))


# (a) everything the builders define
for b in ("main", "2"):
    for name, d in DEFS[b].items():
        r = row(d["kind"], name)
        r["defined_in_" + ("main" if b == "main" else "branch2") + "_build_js"] = "yes"
        r["nargs"] = r["nargs"] or d["nargs"]
        if b == "main" and not r["definition_head_main"]:
            r["definition_head_main"] = d["head"]
        if b == "2" and not r["definition_head_main"]:
            r["definition_head_main"] = "[branch 2] " + d["head"]
        if d["kind"].startswith("environment"):
            r["used_in_main_book_tex_body"] = USE["main"]["env_body"].get(name, 0)
            r["used_in_branch2_book_tex_body"] = USE["2"]["env_body"].get(name, 0)
        elif d["kind"].startswith("lua"):
            pass
        else:
            r["used_in_main_book_tex_body"] = USE["main"]["cs_body"].get(name, 0)
            r["used_in_main_book_tex_preamble"] = USE["main"]["cs_pre"].get(name, 0)
            r["used_in_branch2_book_tex_body"] = USE["2"]["cs_body"].get(name, 0)

# (b) control sequences used in the saved books
for b, key in (("main", "used_in_main_book_tex_body"), ("2", "used_in_branch2_book_tex_body")):
    for name, cnt in USE[b]["cs_body"].most_common():
        r = row("control-sequence", name)
        r[key] = cnt
    for name, cnt in USE[b]["env_body"].most_common():
        r = row("environment", name)
        r[key] = cnt
for name, cnt in USE["main"]["cs_pre"].items():
    row("preamble-only-control-sequence", name)["used_in_main_book_tex_preamble"] = cnt

# (c) the double-backslash control symbol
r = row("control-symbol", "\\\\ (double backslash)")
r["used_in_main_book_tex_body"] = USE["main"]["double_backslash_body"]
r["used_in_branch2_book_tex_body"] = USE["2"]["double_backslash_body"]

# classification of everything not defined by the builders
def NEWIF_STEM(bare):
    """showpagebordertrue / showpageborderfalse -> showpageborder (defined by newif)"""
    return bare[: len(bare) - (5 if bare.endswith("false") else 4)]

for name, r in rows.items():
    bare = name.split(" ")[0]
    if r["kind"] == "environment":
        r["defined_by_loaded_tex_file"] = PROVIDER.get(bare, "(builder-defined)" if r["defined_in_main_build_js"] == "yes" or r["defined_in_branch2_build_js"] == "yes" else "unknown (not found in loaded files)")
    elif r["kind"] == "control-symbol":
        r["defined_by_loaded_tex_file"] = "TeX primitive (line break)"
    elif r["defined_in_main_build_js"] == "yes" or r["defined_in_branch2_build_js"] == "yes":
        r["defined_by_loaded_tex_file"] = "(builder-defined)"
    elif bare in PRIMITIVES:
        r["defined_by_loaded_tex_file"] = "TeX/LuaTeX primitive"
    elif bare in PLAIN_TEX:
        r["defined_by_loaded_tex_file"] = "plain TeX parameter (built into the format)"
    elif (bare.endswith("true") or bare.endswith("false")) and NEWIF_STEM(bare) in DEFS["main"] and DEFS["main"][NEWIF_STEM(bare)]["kind"] == "newif":
        r["defined_by_loaded_tex_file"] = "(builder-defined newif: " + NEWIF_STEM(bare) + ")"
    elif bare.startswith("if") and bare[2:] in DEFS["main"] and DEFS["main"][bare[2:]]["kind"] == "newif":
        r["defined_by_loaded_tex_file"] = "(builder-defined newif)"
    elif bare.startswith("@"):
        r["defined_by_loaded_tex_file"] = "LaTeX kernel internal (@-command)"
    else:
        r["defined_by_loaded_tex_file"] = PROVIDER.get(bare, "unknown (not found in loaded files)")
    a, bj = red_refs(bare) if r["kind"] != "control-symbol" else (0, 0)
    r["red_adapter_source_refs"], r["red_build_js_source_refs"] = a, bj
    rep = RED_REPRESENTATION.get(bare)
    if not rep:
        rep = "referenced in adapter — review (Stage 4)" if a else "to be reviewed (Stage 4)"
    r["first_pass_red_representation"] = rep

order = sorted(rows.items(), key=lambda kv: (-kv[1]["used_in_main_book_tex_body"], -kv[1]["used_in_branch2_book_tex_body"],
                                           kv[1]["kind"], kv[0]))
with open(os.path.join(OUT, "LEGACY_MACRO_INVENTORY.csv"), "w", newline="", encoding="utf-8-sig") as f:
    w = csv.DictWriter(f, fieldnames=list(next(iter(order))[1].keys()))
    w.writeheader()
    # a definition head may quote a default value verbatim (the copyright
    # footer of build.js:82 contains an e-mail address): never reproduced, only masked
    secrets = SECRETS.load_all([os.path.join(WT_MAIN, "config.json")],
                               [os.path.join(WT_MAIN, "build.js")])
    for _, r in order:
        w.writerow({k: SECRETS.mask_text(str(v), secrets) for k, v in r.items()})

# ---------------------------------------------------------------- markdown summary
L = ["### מאקרו-יסוד: כל הפקודות והסביבות בשימוש בגוף `main/book.tex` (מיון לפי תדירות)", ""]
L.append("| פקודה/סביבה | בגוף main/book.tex | בגוף 2/book.tex | הוגדרה ב-build.js (main / 2) | סופקה על ידי | ייצוג ראשון ב-RED | הפניות במתאם | הפניות ב-build.js של RED |")
L.append("|---|---|---|---|---|---|---|---|")
for name, r in order:
    if r["used_in_main_book_tex_body"] == 0 and r["used_in_branch2_book_tex_body"] == 0:
        continue
    shown = ("`\\" + name + "`") if r["kind"] in ("control-sequence", "macro") else ("`\\begin{" + name + "}`" if r["kind"] == "environment" else "`\\\\`")
    L.append("| {shown} | {m} | {b2} | {dm} / {d2} | {prov} | {rep} | {a} | {bj} |".format(
        shown=shown, m=r["used_in_main_book_tex_body"], b2=r["used_in_branch2_book_tex_body"],
        dm=r["defined_in_main_build_js"] or "no", d2=r["defined_in_branch2_build_js"] or "no",
        prov=r["defined_by_loaded_tex_file"], rep=r["first_pass_red_representation"],
        a=r["red_adapter_source_refs"], bj=r["red_build_js_source_refs"]))
L.append("")
L.append("### מאקרו-יסוד שהוגדרו ב-builder אך אינם בשימוש בשני ספרי ה-book.tex השמורים")
L.append("")
L.append("| שם | סוג | הוגדר ב-main | הוגד ב-2 | nargs | ראש ההגדרה |")
L.append("|---|---|---|---|---|---|")
for name, r in order:
    if r["used_in_main_book_tex_body"] or r["used_in_branch2_book_tex_body"]:
        continue
    L.append("| `{n}` | {k} | {dm} | {d2} | {na} | {h} |".format(
        n=name, k=r["kind"], dm=r["defined_in_main_build_js"] or "no", d2=r["defined_in_branch2_build_js"] or "no",
        na=r["nargs"], h=r["definition_head_main"].replace("|", "\\|")))
L.append("")
L.append("קובצי TeX שנטענו בהידור הישן ושימשו לסיווג: " + ", ".join("`" + os.path.basename(p) + "`" for p in FILES))
L.append("")
with open(os.path.join(OUT, "stage1_macro_summary.md"), "w", encoding="utf-8") as f:
    f.write(SECRETS.mask_text("\n".join(L) + "\n", secrets))

kinds = Counter(r["kind"] for _, r in order)
unknown = [n for n, r in order if r["defined_by_loaded_tex_file"].startswith("unknown")]
print("rows:", len(order), "| kinds:", dict(kinds))
print("main body distinct control sequences:", len(USE["main"]["cs_body"]), "| environments:", dict(USE["main"]["env_body"]))
print("branch-2 body distinct control sequences:", len(USE["2"]["cs_body"]), "| environments:", dict(USE["2"]["env_body"]))
print("builder defs main:", len(DEFS["main"]), "| branch 2:", len(DEFS["2"]))
print("loaded tex files:", len(FILES))
print("unresolved (not builder / primitive / loaded file):", unknown)
