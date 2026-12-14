#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Shared secret handling for the TorahTypeset recovery stages.

The repository's config files carry two values that must never be reproduced
in any document this work produces: the API key (`geminiApiKey`) and the
default copyright footer (`copyrightText`, which contains an e-mail address).
Both are already public in the upstream repository; the rule here is only
that our own outputs do not copy them.

`load_secrets()` reads the values from the config files into memory and
returns {value: label}; nothing in this module ever prints a value.
`scan_text()` reports what kind of value a text contains, never the value.
`mask_text()` replaces the values (and any bare e-mail address) by a mask.
"""
import json
import re

# (config key, label used in the mask that replaces the value)
SECRET_KEYS = (('geminiApiKey', 'מפתח API'), ('copyrightText', 'טקסט זכויות ברירת המחדל של build.js:82'))
EMAIL_RE = re.compile(r'[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}')
EMAIL_MASK = '<דוא"ל מוסתר>'


def load_secrets(config_paths):
    """Return {sensitive value: label} for every value found in the given config files."""
    found = {}
    for cfg_path in config_paths:
        try:
            with open(cfg_path, encoding='utf-8') as fh:
                c = json.load(fh)
        except Exception:
            continue
        if not isinstance(c, dict):
            continue
        for key, label in SECRET_KEYS:
            v = c.get(key)
            if isinstance(v, str) and len(v) >= 6 and v not in found:
                found[v] = label
    return found


# the hard-coded default footer, quoted in DEFAULT_CONFIG (build.js:82) and
# again as a fallback in the preamble builder (build.js:1926)
COPYRIGHT_LITERAL = re.compile(r"copyrightText\s*(?::|\|\|)\s*'((?:[^'\\]|\\.)*)'")


def default_copyright(build_js_paths):
    """Return {literal: label} for every hard-coded copyright default found in the given builders."""
    found = {}
    for p in build_js_paths:
        try:
            with open(p, encoding='utf-8') as fh:
                txt = fh.read()
        except Exception:
            continue
        for m in COPYRIGHT_LITERAL.finditer(txt):
            v = m.group(1)
            if len(v) >= 6 and v not in found:
                found[v] = 'טקסט זכויות ברירת המחדל של build.js:82'
    return found


def load_all(config_paths, build_js_paths=()):
    """Config values plus the hard-coded defaults of the builders."""
    found = load_secrets(config_paths)
    for v, label in default_copyright(build_js_paths).items():
        found.setdefault(v, label)
    return found


def scan_text(txt, secrets):
    """Return a sorted list of labels ('secret', 'e-mail pattern') for what the text contains."""
    labels = []
    if any(s in txt for s in secrets):
        labels.append('secret')
    if EMAIL_RE.search(txt):
        labels.append('e-mail pattern')
    return labels


def mask_text(txt, secrets):
    """Replace sensitive values (longest first) and bare e-mail addresses by explicit masks."""
    for s in sorted(secrets, key=len, reverse=True):
        if EMAIL_RE.fullmatch(s):
            continue  # an e-mail on its own is handled by the generic rule below
        txt = txt.replace(s, f'<מוסתר — {secrets[s]}>')
    return EMAIL_RE.sub(EMAIL_MASK, txt)
