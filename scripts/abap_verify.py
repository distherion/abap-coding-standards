#!/usr/bin/env python3
"""Read-only static verifier for ABAP 7.50 abapGit changes.

Runs mechanical checks that a reviewer can execute independently of the
refactoring specialist: normalized/token diff, block balance, METHODS/METHOD
consistency, duplicate local declarations, unresolved classic locals,
forbidden token glue, broken composite operators, index operations on generic
ANY TABLE / HASHED TABLE parameters, built-in type length/precision modifiers
in method signatures, encoding/whitespace/line length, skill reference files,
rule:<slug> references and mandatory unique rule slugs,
message-class XML, and the paired ZIP archive.

Exit code 0 = PASS (no FAIL checks), 1 = FAIL.
No network access, Python 3.9+, standard library only.
"""
from __future__ import annotations

import argparse
import difflib
import os
import re
import sys
import xml.etree.ElementTree as ET
import zipfile
from collections import defaultdict


DEFAULT_RULES_DIR = os.path.expanduser(
    "~/.config/opencode/skills/abap-coding-standards/reference"
)
DEFAULT_SKILL_MD = os.path.expanduser(
    "~/.config/opencode/skills/abap-coding-standards/SKILL.md"
)
FORBIDDEN_GLUE_RE = re.compile(
    r"(?i)(?<![A-Za-z0-9_])(?:VALUE|CONV|CORRESPONDING|NEW)#\s*\("
)
RULE_REF_RE = re.compile(r"\b([A-Za-z0-9_-]+\.md):(\d+)\b")
RULE_LINE_RE = re.compile(r"^- \*\*\[[^\]]+\](?:\*\*)?")
RULE_SLUG_DECL_RE = re.compile(r"<!--\s*rule:\s*([a-z0-9][a-z0-9-]*)\s*-->")
RULE_SLUG_REF_RE = re.compile(r"(?<!<)\brule:([a-z0-9][a-z0-9-]+)\b")
LOCAL_PREFIX_RE = re.compile(
    r"^(?:iv|ev|cv|rv|is|it|cs|ct|rs|rt|lv|ls|lt|lo|lr)_[a-z0-9_]+$",
    re.IGNORECASE,
)

OPEN_BLOCKS = {
    "IF": "ENDIF",
    "LOOP": "ENDLOOP",
    "CASE": "ENDCASE",
    "TRY": "ENDTRY",
    "DO": "ENDDO",
    "WHILE": "ENDWHILE",
    "METHOD": "ENDMETHOD",
    "CLASS": "ENDCLASS",
    "INTERFACE": "ENDINTERFACE",
    "FORM": "ENDFORM",
    "FUNCTION": "ENDFUNCTION",
}
CLOSE_BLOCKS = {v: k for k, v in OPEN_BLOCKS.items()}
CLASS_DEFERRED_OK = {"DEFERRED", "LOAD"}


class Checker:
    def __init__(self, quiet=False):
        self.items = []
        self.quiet = quiet

    def add(self, status, name, detail=""):
        self.items.append((status, name, detail))

    def has_fail(self):
        return any(status == "FAIL" for status, _, _ in self.items)

    def render(self):
        lines = []
        for status, name, detail in self.items:
            if self.quiet and status in ("PASS", "INFO"):
                continue
            suffix = ": " + detail if detail else ""
            lines.append("%s %s%s" % (status, name, suffix))
        fails = sum(1 for s, _, _ in self.items if s == "FAIL")
        warns = sum(1 for s, _, _ in self.items if s == "WARN")
        lines.append("RESULT: %s (FAIL=%d, WARN=%d)" % (
            "FAIL" if fails else "PASS", fails, warns))
        return "\n".join(lines)


class Token:
    __slots__ = ("kind", "value", "line", "start", "end")

    def __init__(self, kind, value, line, start=None, end=None):
        self.kind = kind
        self.value = value
        self.line = line
        self.start = start
        self.end = end

    @property
    def up(self):
        return self.value.upper()

    def __repr__(self):
        return "Token(%s,%r,%d)" % (self.kind, self.value, self.line)


def lex_abap(text):
    """Tokenize ABAP, keeping comments and literals as single tokens."""
    tokens = []
    i = 0
    n = len(text)
    line = 1
    at_line_start = True
    ident_start = set("ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz_/")
    ident_body = ident_start | set("0123456789~")
    multi_ops = ("->", "=>", "<=", ">=", "<>", "&&", "+=", "-=", "*=", "/=", "**")
    while i < n:
        c = text[i]
        if c == "\n":
            line += 1
            i += 1
            at_line_start = True
            continue
        if c in " \t\r":
            i += 1
            continue
        if at_line_start and c == "*":
            j = text.find("\n", i)
            j = n if j < 0 else j
            tokens.append(Token("comment", text[i:j].rstrip(), line, i, j))
            i = j
            continue
        if c == '"':
            j = text.find("\n", i)
            j = n if j < 0 else j
            tokens.append(Token("comment", text[i:j].rstrip(), line, i, j))
            i = j
            continue
        at_line_start = False
        if c in ("'", "`"):
            quote = c
            j = i + 1
            buf = [c]
            while j < n:
                ch = text[j]
                if ch == "\n":
                    line += 1
                if ch == quote:
                    if quote == "'" and j + 1 < n and text[j + 1] == "'":
                        buf.append("''")
                        j += 2
                        continue
                    buf.append(quote)
                    j += 1
                    break
                buf.append(ch)
                j += 1
            tokens.append(Token("str", "".join(buf), line, i, j))
            i = j
            continue
        if c == "|":
            j = i + 1
            buf = [c]
            while j < n:
                ch = text[j]
                if ch == "\n":
                    line += 1
                if ch == "\\" and j + 1 < n:
                    buf.append(ch)
                    buf.append(text[j + 1])
                    j += 2
                    continue
                if ch == "|":
                    buf.append("|")
                    j += 1
                    break
                buf.append(ch)
                j += 1
            tokens.append(Token("str", "".join(buf), line, i, j))
            i = j
            continue
        if c.isdigit():
            j = i + 1
            while j < n and text[j].isdigit():
                j += 1
            if j < n and text[j] == "." and j + 1 < n and text[j + 1].isdigit():
                j += 1
                while j < n and text[j].isdigit():
                    j += 1
            tokens.append(Token("num", text[i:j], line, i, j))
            i = j
            continue
        if c in ident_start:
            j = i + 1
            while j < n:
                ch = text[j]
                if ch in ident_body:
                    j += 1
                    continue
                if ch == "-" and j + 1 < n and (text[j + 1].isalnum() or text[j + 1] in "_"):
                    j += 1
                    continue
                break
            tokens.append(Token("ident", text[i:j], line, i, j))
            i = j
            continue
        matched_op = None
        for op in multi_ops:
            if text.startswith(op, i):
                matched_op = op
                break
        if matched_op:
            tokens.append(Token("op", matched_op, line, i, i + len(matched_op)))
            i += len(matched_op)
            continue
        tokens.append(Token("punct", c, line, i, i + 1))
        i += 1
    return tokens


def split_statements(tokens):
    stmts = []
    cur = []
    depth = 0
    for t in tokens:
        if t.kind == "comment":
            continue
        cur.append(t)
        if t.value == "(":
            depth += 1
        elif t.value == ")":
            depth = max(0, depth - 1)
        elif t.value == "." and depth == 0:
            stmts.append(cur[:-1])
            cur = []
    if cur:
        stmts.append(cur)
    return stmts


def stmt_head(stmt):
    return stmt[0].up if stmt else ""


def is_ident_tok(tok):
    return tok.kind == "ident"


def parse_constructor_hashes(tokens):
    """Normalize VALUE <type>( / CONV <type>( / ... to VALUE #( for token mode."""
    ctor = {"VALUE", "CONV", "CORRESPONDING", "NEW"}
    out = []
    i = 0
    while i < len(tokens):
        t = tokens[i]
        if (
            t.up in ctor
            and i + 2 < len(tokens)
            and is_ident_tok(tokens[i + 1])
            and tokens[i + 2].value == "("
        ):
            out.append(t)
            out.append(Token("punct", "#", tokens[i + 1].line))
            i += 2
            continue
        out.append(t)
        i += 1
    return out


def token_values(tokens):
    return [t.value for t in tokens]


def format_token_sample(tokens, limit=40):
    vals = [t.value for t in tokens]
    if len(vals) > limit:
        return " ".join(vals[:limit]) + " ..."
    return " ".join(vals)


def check_encoding_and_style(text, checker, max_len, strict_len):
    whitespace_issues = []
    if "\r" in text:
        whitespace_issues.append("CR=%d" % text.count("\r"))
    if "\t" in text:
        whitespace_issues.append("TAB=%d" % text.count("\t"))
    trailing = [i + 1 for i, ln in enumerate(text.splitlines()) if ln.rstrip() != ln]
    if trailing:
        whitespace_issues.append("trailing_whitespace_lines=%s" % (
            ",".join(map(str, trailing[:10])) + ("..." if len(trailing) > 10 else "")))
    if text.startswith("\ufeff"):
        whitespace_issues.append("UTF-8 BOM")
    if whitespace_issues:
        checker.add("FAIL", "style-whitespace", "; ".join(whitespace_issues))
    else:
        checker.add("PASS", "style-whitespace", "UTF-8/LF, no CR/tabs/trailing spaces/BOM")

    lines = text.splitlines()
    over = [(i + 1, len(ln)) for i, ln in enumerate(lines) if len(ln) > max_len]
    longest = max((len(ln) for ln in lines), default=0)
    detail = "max=%d, >%d: %d" % (longest, max_len, len(over))
    if over:
        sample = ", ".join("%d:%d" % (ln, ln_len) for ln, ln_len in over[:12])
        if len(over) > 12:
            sample += ", ..."
        detail += " [" + sample + "]"
    if over:
        checker.add("FAIL" if strict_len else "WARN", "line-length", detail)
    else:
        checker.add("PASS", "line-length", detail)


def check_block_balance(stmts, checker):
    stack = []
    errors = []
    for stmt in stmts:
        head = stmt_head(stmt)
        if head in OPEN_BLOCKS:
            if head == "CLASS":
                if any(t.up in CLASS_DEFERRED_OK for t in stmt[1:]):
                    continue
            stack.append((head, stmt[0].line))
        elif head in CLOSE_BLOCKS:
            want = CLOSE_BLOCKS[head]
            if not stack:
                errors.append("%s at line %d without %s" % (head, stmt[0].line, want))
                continue
            opened, oline = stack[-1]
            if opened != want:
                errors.append(
                    "%s at line %d closes %s opened at line %d" %
                    (head, stmt[0].line, opened, oline))
                # best effort: pop until matching
                while stack and stack[-1][0] != want:
                    stack.pop()
                if stack:
                    stack.pop()
            else:
                stack.pop()
    for opened, oline in stack:
        errors.append("%s opened at line %d has no %s" % (opened, oline, OPEN_BLOCKS[opened]))
    if errors:
        checker.add("FAIL", "block-balance", "; ".join(errors[:20]))
    else:
        checker.add("PASS", "block-balance", "all block pairs balanced")


def parse_method_signature(stmt):
    """Return (name, params_set) from a METHODS/CLASS-METHODS statement."""
    if len(stmt) < 2:
        return None, set()
    name = stmt[1].value
    params = set()
    sections = {"IMPORTING", "EXPORTING", "CHANGING", "RETURNING",
                "RAISING", "EXCEPTIONS"}
    cur_section = None
    i = 2
    while i < len(stmt):
        t = stmt[i]
        up = t.up
        if up in sections:
            cur_section = up
            i += 1
            continue
        if cur_section in ("IMPORTING", "EXPORTING", "CHANGING", "RETURNING"):
            if up in ("VALUE", "REFERENCE") and i + 3 < len(stmt) and stmt[i + 1].value == "(":
                inner = stmt[i + 2]
                if is_ident_tok(inner):
                    params.add(inner.value.lower())
                while i < len(stmt) and stmt[i].value != ")":
                    i += 1
                i += 1
                continue
            if up in ("TYPE", "LIKE"):
                i += 1
                continue
            if is_ident_tok(t) and i + 1 < len(stmt) and stmt[i + 1].up in ("TYPE", "LIKE"):
                params.add(t.value.lower())
                i += 1
                continue
        i += 1
    return name, params


def declared_names_in_stmt(stmt):
    """Collect declared names from one statement (classic and inline)."""
    names = []
    if not stmt:
        return names
    head = stmt_head(stmt)
    # inline DATA(...) anywhere in the statement
    for i, t in enumerate(stmt):
        if t.up == "DATA" and i + 3 < len(stmt) and stmt[i + 1].value == "(":
            if is_ident_tok(stmt[i + 2]) and stmt[i + 3].value == ")":
                names.append(stmt[i + 2].value)
        if t.up == "FIELD-SYMBOL" and i + 2 < len(stmt) and stmt[i + 1].value == "(":
            j = i + 2
            if j < len(stmt) and stmt[j].value == "<":
                j += 1
                if j < len(stmt) and is_ident_tok(stmt[j]):
                    names.append("<" + stmt[j].value + ">")
            elif j < len(stmt) and is_ident_tok(stmt[j]):
                names.append("<" + stmt[j].value + ">")
        if t.up == "FIELD-SYMBOLS":
            j = i + 1
            while j < len(stmt):
                if stmt[j].value == "<" and j + 2 < len(stmt) and stmt[j + 2].value == ">":
                    if is_ident_tok(stmt[j + 1]):
                        names.append("<" + stmt[j + 1].value + ">")
                    j += 3
                    continue
                j += 1
    classic_heads = {"DATA", "CLASS-DATA", "STATICS", "CONSTANTS", "FIELD-SYMBOLS"}
    if head not in classic_heads:
        return names
    if head == "FIELD-SYMBOLS":
        return names
    rest = stmt[1:]
    if not rest:
        return names
    if rest[0].value == ":":
        segments = []
        seg = []
        depth = 0
        for t in rest[1:]:
            if t.value == "(":
                depth += 1
            elif t.value == ")":
                depth = max(0, depth - 1)
            if t.value == "," and depth == 0:
                segments.append(seg)
                seg = []
            else:
                seg.append(t)
        if seg:
            segments.append(seg)
    else:
        segments = [rest]
    for seg in segments:
        if not seg:
            continue
        up0 = seg[0].up
        if up0 == "(":
            continue
        if up0 == "BEGIN":
            for k in range(len(seg) - 1):
                if seg[k].up == "OF" and is_ident_tok(seg[k + 1]):
                    names.append(seg[k + 1].value)
                    break
            continue
        if up0 == "END":
            continue
        if is_ident_tok(seg[0]):
            names.append(seg[0].value)
    return names


def check_methods_and_locals(stmts, checker):
    declared = {}
    declared_dups = []
    implemented = {}
    impl_dups = []
    class_decls = set()
    methods_locals = defaultdict(list)
    methods_used = defaultdict(list)
    method_order = []
    in_method = None
    method_signature_known = set()

    for stmt in stmts:
        head = stmt_head(stmt)
        if head in ("METHODS", "CLASS-METHODS"):
            name, params = parse_method_signature(stmt)
            if name:
                key = name.lower()
                if key in declared:
                    declared_dups.append("%s (lines %d, %d)" % (
                        name, declared[key]["line"], stmt[0].line))
                is_redef = any(t.up == "REDEFINITION" for t in stmt)
                declared[key] = {"name": name, "line": stmt[0].line,
                                 "params": params, "redefinition": is_redef}
            continue
        if head == "METHOD":
            if len(stmt) >= 2:
                name = stmt[1].value
                key = name.lower()
                if key in implemented:
                    impl_dups.append("%s (lines %d, %d)" % (
                        name, implemented[key].line, stmt[0].line))
                implemented[key] = Token("method", name, stmt[0].line)
                in_method = {
                    "key": key,
                    "name": name,
                    "line": stmt[0].line,
                    "locals": set(),
                    "local_list": [],
                    "used": [],
                }
                method_order.append(in_method)
            continue
        if head == "ENDMETHOD":
            if in_method is not None:
                methods_locals[in_method["key"]].append(in_method)
                in_method = None
            continue
        if in_method is None:
            class_decls.update(x.lower() for x in declared_names_in_stmt(stmt))
            continue
        # inside method implementation body
        for nm in declared_names_in_stmt(stmt):
            low = nm.lower()
            if low in in_method["locals"]:
                in_method["local_list"].append(nm)
            else:
                in_method["locals"].add(low)
        depth = 0
        loop_where_idx = None
        if head == "LOOP":
            for j, tok in enumerate(stmt):
                if tok.up == "WHERE":
                    loop_where_idx = j
                    break
        for idx, t in enumerate(stmt):
            if t.value == "(":
                depth += 1
            elif t.value == ")":
                depth = max(0, depth - 1)
            if loop_where_idx is not None and idx > loop_where_idx:
                continue
            if t.kind != "ident" or not LOCAL_PREFIX_RE.match(t.value):
                continue
            nxt = stmt[idx + 1] if idx + 1 < len(stmt) else None
            prv = stmt[idx - 1] if idx > 0 else None
            # field symbol reference <fs>, component a-b, member ->/=> attr
            if prv is not None and prv.value in ("<", "-", "->", "=>"):
                continue
            # method/function name followed by '(' is a call, not a local
            if nxt is not None and nxt.value == "(":
                continue
            # named parameter label inside a call: ident '=' at paren depth > 0
            if nxt is not None and nxt.value == "=" and depth > 0:
                continue
            in_method["used"].append((t.value, t.line))

    # duplicate local declarations per method
    dup_errors = []
    for m in method_order:
        counts = defaultdict(int)
        for nm in m["local_list"]:
            counts[nm.lower()] += 1
        for nm, cnt in sorted(counts.items()):
            if cnt:
                dup_errors.append(
                    "method %s line %d: '%s' declared %d times" %
                    (m["name"], m["line"], nm, cnt + 1))
    if dup_errors:
        checker.add("FAIL", "duplicate-declarations", "; ".join(dup_errors[:20]))
    else:
        checker.add("PASS", "duplicate-declarations",
                    "no repeated DATA/FIELD_SYMBOL declarations per method")

    # declared vs implemented methods
    missing_impl = []
    missing_decl = []
    interface_impl = 0
    for key, info in declared.items():
        if key not in implemented:
            missing_impl.append("%s (line %d)" % (info["name"], info["line"]))
    for key, tok in implemented.items():
        if key not in declared:
            if "~" in tok.value:
                interface_impl += 1
            else:
                missing_decl.append("%s (line %d)" % (tok.value, tok.line))
    errs = []
    if declared_dups:
        errs.append("duplicate METHODS: " + ",".join(declared_dups))
    if impl_dups:
        errs.append("duplicate METHOD: " + ",".join(impl_dups))
    if missing_impl:
        errs.append("declared but not implemented: " + ",".join(missing_impl))
    if missing_decl:
        errs.append("implemented but not declared: " + ",".join(missing_decl))
    if errs:
        checker.add("FAIL", "methods-consistency", "; ".join(errs))
    else:
        note = "declared=%d implemented=%d" % (len(declared), len(implemented))
        if interface_impl:
            note += " interface_methods=%d" % interface_impl
        checker.add("PASS", "methods-consistency", note)

    # unresolved classic local references in methods
    unresolved = []
    skipped_unknown_sig = []
    for m in method_order:
        key = m["key"]
        decl = declared.get(key)
        if decl is None:
            if "~" not in m["name"]:
                skipped_unknown_sig.append(m["name"])
            continue
        if decl.get("redefinition"):
            continue
        known = set(decl["params"])
        known.update(m["locals"])
        known.update(class_decls)
        reported = set()
        for name, line in m["used"]:
            low = name.lower()
            if low in known or low in reported:
                continue
            reported.add(low)
            unresolved.append("%s:%d %s in method %s" % (
                m["name"], line, name, m["name"]))
    if unresolved:
        checker.add("FAIL", "unresolved-locals", "; ".join(unresolved[:20]))
    else:
        detail = "no unresolved prefixed locals/params in methods"
        if skipped_unknown_sig:
            detail += " (signature unavailable: %s)" % ",".join(skipped_unknown_sig[:5])
        checker.add("PASS", "unresolved-locals", detail)


def check_forbidden_glue(text, checker):
    hits = []
    for i, line in enumerate(text.splitlines(), 1):
        for m in FORBIDDEN_GLUE_RE.finditer(line):
            hits.append("line %d: %s" % (i, m.group(0).strip()))
    if hits:
        checker.add("FAIL", "forbidden-glue", "; ".join(hits[:20]))
    else:
        checker.add("PASS", "forbidden-glue",
                    "no VALUE#( / CONV#( / CORRESPONDING#( / NEW#(")


BROKEN_OP_LABELS = {
    ("=", ">"): "=>",
    ("?", "="): "?=",
    ("<", "="): "<=",
    ("<", ">"): "<>",
    ("+", "="): "+=",
    ("-", "="): "-=",
    ("*", "="): "*=",
    ("/", "="): "/=",
}


def check_broken_operator(stmts, checker, path):
    fname = os.path.basename(path) if path else "<file>"
    hits = []
    for stmt in stmts:
        toks = [t for t in stmt if t.kind != "comment"]
        for i in range(len(toks) - 1):
            a, b = toks[i], toks[i + 1]
            if a.kind == "str" or b.kind == "str":
                continue
            if a.end is not None and b.start is not None and b.start == a.end:
                continue  # touching tokens, e.g. a valid ?= (lexed as ? + =)
            label = BROKEN_OP_LABELS.get((a.value, b.value))
            if a.value == "-" and b.value == ">":
                if i + 2 < len(toks) and toks[i + 2].value == "*":
                    label = "->*"
                else:
                    label = "->"
            elif a.value == ">" and b.value == "=":
                # closing '>' of a field symbol <fs> followed by '='
                if i >= 2 and toks[i - 2].value == "<" and is_ident_tok(toks[i - 1]):
                    continue
                label = ">="
            if label:
                hits.append("%s:%d broken '%s' (%s %s)" % (
                    fname, a.line, label, a.value, b.value))
    if hits:
        checker.add("FAIL", "broken-operator", "; ".join(hits[:20]))
    else:
        checker.add("PASS", "broken-operator",
                    "no composite operator split by whitespace (= > / - > / ? = / >= / <= / <>)")


GENERIC_TABLE_KINDS = {"ANY", "HASHED"}
FORMAL_SECTIONS = {"IMPORTING", "EXPORTING", "CHANGING", "USING", "TABLES"}


def _name_before_type(stmt, type_idx):
    j = type_idx - 1
    while j >= 0 and stmt[j].value == "!":
        j -= 1
    if j >= 0 and stmt[j].value == ")":
        depth = 1
        k = j - 1
        while k >= 0:
            if stmt[k].value == ")":
                depth += 1
            elif stmt[k].value == "(":
                depth -= 1
                if depth == 0:
                    break
            k -= 1
        if k > 0:
            m = k - 1
            while m >= 0 and stmt[m].value == "!":
                m -= 1
            if m >= 0 and is_ident_tok(stmt[m]):
                return stmt[m].value.lower()
        return None
    if j >= 0 and is_ident_tok(stmt[j]):
        return stmt[j].value.lower()
    return None


def _is_generic_table_type(tokens):
    for i in range(len(tokens) - 2):
        if (tokens[i].up in ("TYPE", "LIKE")
                and tokens[i + 1].up in GENERIC_TABLE_KINDS
                and tokens[i + 2].up == "TABLE"):
            return True
    return False


def _generic_formal_params(stmt):
    """Names of formal parameters typed ANY TABLE / HASHED TABLE in a METHODS stmt."""
    head = stmt_head(stmt)
    if head not in ("METHODS", "CLASS-METHODS", "FORM", "FUNCTION"):
        return set()
    names = set()
    cur_section = None
    for i, t in enumerate(stmt):
        if t.up in FORMAL_SECTIONS or t.up in ("RETURNING", "RAISING", "EXCEPTIONS"):
            cur_section = t.up
            continue
        if cur_section not in FORMAL_SECTIONS:
            continue
        if (t.up in ("TYPE", "LIKE") and i + 2 < len(stmt)
                and stmt[i + 1].up in GENERIC_TABLE_KINDS
                and stmt[i + 2].up == "TABLE"):
            nm = _name_before_type(stmt, i)
            if nm:
                names.add(nm)
    return names


def _declared_generic_table_names(stmt):
    """Locals declared TYPE ANY TABLE / TYPE HASHED TABLE in one statement."""
    head = stmt_head(stmt)
    if head not in ("DATA", "CLASS-DATA", "STATICS", "FIELD-SYMBOLS", "FIELD-SYMBOL"):
        return set()
    rest = stmt[1:]
    if not rest:
        return set()
    if rest[0].value == ":":
        segments, seg, depth = [], [], 0
        for t in rest[1:]:
            if t.value == "(":
                depth += 1
            elif t.value == ")":
                depth = max(0, depth - 1)
            if t.value == "," and depth == 0:
                segments.append(seg)
                seg = []
            else:
                seg.append(t)
        if seg:
            segments.append(seg)
    else:
        segments = [rest]
    names = set()
    for seg in segments:
        if not seg or not _is_generic_table_type(seg):
            continue
        if head in ("FIELD-SYMBOLS", "FIELD-SYMBOL"):
            for i in range(len(seg) - 2):
                if (seg[i].value == "<" and is_ident_tok(seg[i + 1])
                        and seg[i + 2].value == ">"):
                    names.add("<" + seg[i + 1].value.lower() + ">")
                    break
        else:
            for t in seg:
                if t.kind == "ident":
                    names.add(t.value.lower())
                    break
    return names


def _name_at(toks, idx, name):
    if idx < 0 or idx >= len(toks):
        return False
    if name.startswith("<") and name.endswith(">"):
        inner = name[1:-1]
        return (idx + 2 < len(toks) and toks[idx].value == "<"
                and is_ident_tok(toks[idx + 1])
                and toks[idx + 1].value.lower() == inner
                and toks[idx + 2].value == ">")
    return is_ident_tok(toks[idx]) and toks[idx].value.lower() == name


def _stmt_refs_name(toks, name):
    for i in range(len(toks)):
        if _name_at(toks, i, name):
            return True
    return False


def _has_index_keyword(toks, start):
    """INDEX used as a statement addition, not a condition field name."""
    for i in range(start, len(toks)):
        t = toks[i]
        if t.up == "WHERE":
            break
        if t.up != "INDEX":
            continue
        prev = toks[i - 1] if i > 0 else None
        nxt = toks[i + 1] if i + 1 < len(toks) else None
        if prev is not None and prev.value in ("-", "->", "=>"):
            continue
        if nxt is not None and nxt.value == "=":
            continue
        return True
    return False


def _is_key_table_expression(inner):
    if not inner:
        return True
    if inner[0].up in ("KEY", "WITH"):
        return True
    return any(t.value == "=" for t in inner)


def _index_op_kind(toks, name):
    head = stmt_head(toks)
    name_len = 3 if (name.startswith("<") and name.endswith(">")) else 1
    if head == "READ" and len(toks) > 2 and toks[1].up == "TABLE":
        if _name_at(toks, 2, name) and _has_index_keyword(toks, 2 + name_len):
            return "READ TABLE ... INDEX"
    if head in ("DELETE", "MODIFY", "INSERT"):
        if _stmt_refs_name(toks, name) and _has_index_keyword(toks, 1):
            return "%s ... INDEX" % head
    if head == "LOOP" and len(toks) > 2 and toks[1].up == "AT":
        if _name_at(toks, 2, name):
            for t in toks[2 + name_len:]:
                if t.up == "WHERE":
                    break
                if t.up in ("FROM", "TO"):
                    return "LOOP AT ... FROM/TO"
    n = len(toks)
    for i in range(n):
        if not _name_at(toks, i, name):
            continue
        j = i + name_len
        if j >= n or toks[j].value != "[":
            continue
        depth = 1
        k = j + 1
        inner = []
        while k < n:
            v = toks[k]
            if v.value == "[":
                depth += 1
            elif v.value == "]":
                depth -= 1
                if depth == 0:
                    break
            inner.append(v)
            k += 1
        if not _is_key_table_expression(inner):
            return "table expression %s[ ... ]" % name
    return None


def check_generic_table_index_op(stmts, checker, path):
    fname = os.path.basename(path) if path else "<file>"
    formal_generic = defaultdict(set)
    for stmt in stmts:
        if stmt_head(stmt) in ("METHODS", "CLASS-METHODS"):
            mname = stmt[1].value.lower() if len(stmt) > 1 else None
            g = _generic_formal_params(stmt)
            if mname and g:
                formal_generic[mname].update(g)
    hits = []
    in_method = None
    generic_names = set()
    for stmt in stmts:
        head = stmt_head(stmt)
        if head == "METHOD":
            if len(stmt) >= 2:
                in_method = stmt[1].value.lower()
                generic_names = set(formal_generic.get(in_method, set()))
            continue
        if head == "ENDMETHOD":
            in_method = None
            generic_names = set()
            continue
        if in_method is None:
            continue
        generic_names.update(_declared_generic_table_names(stmt))
        if not generic_names:
            continue
        toks = [t for t in stmt if t.kind != "comment"]
        for name in sorted(generic_names):
            kind = _index_op_kind(toks, name)
            if kind:
                hits.append("%s:%d generic table '%s' used with %s in method %s" % (
                    fname, stmt[0].line, name, kind, in_method))
    if hits:
        checker.add("FAIL", "generic-table-index-op", "; ".join(hits[:20]))
    else:
        checker.add("PASS", "generic-table-index-op",
                    "no index operation on ANY TABLE / HASHED TABLE formal or local")


BUILTIN_TYPES = {
    "C", "N", "P", "X", "D", "T", "I", "INT8", "F", "DECFLOAT16",
    "DECFLOAT34", "S", "B", "STRING", "XSTRING",
    "CLIKE", "CSEQUENCE", "XSEQUENCE", "SIMPLE", "ANY", "DATA",
}
BUILTIN_LEN_ADDITIONS = {"LENGTH", "DECIMALS", "OCCURS"}


def check_formal_param_builtin_length(stmts, checker, path):
    """FAIL on TYPE <built-in> LENGTH/DECIMALS/OCCURS inside a method signature."""
    fname = os.path.basename(path) if path else "<file>"
    hits = []
    for stmt in stmts:
        if stmt_head(stmt) not in ("METHODS", "CLASS-METHODS"):
            continue
        toks = [t for t in stmt if t.kind != "comment"]
        for i in range(len(toks) - 2):
            if toks[i].up != "TYPE":
                continue
            if (toks[i + 1].up in BUILTIN_TYPES
                    and toks[i + 2].up in BUILTIN_LEN_ADDITIONS):
                mname = toks[1].value if len(toks) > 1 else "?"
                hits.append("%s:%d method %s: TYPE %s %s in signature" % (
                    fname, toks[i].line, mname,
                    toks[i + 1].value, toks[i + 2].value))
    if hits:
        checker.add("FAIL", "formal-param-builtin-length", "; ".join(hits[:20]))
    else:
        checker.add("PASS", "formal-param-builtin-length",
                    "no TYPE <built-in> LENGTH/DECIMALS/OCCURS in method signatures")


def check_comments_delta(before_text, after_text, checker, allow_new_comments):
    def count_comments(text):
        return sum(1 for t in lex_abap(text) if t.kind == "comment")
    c_before = count_comments(before_text)
    c_after = count_comments(after_text)
    delta = c_after - c_before
    detail = "comments before=%d after=%d delta=%+d" % (c_before, c_after, delta)
    if delta > 0 and not allow_new_comments:
        checker.add("FAIL", "comments-delta", detail + " (new comments not allowed)")
    elif delta > 0:
        checker.add("WARN", "comments-delta", detail + " (allowed by flag)")
    else:
        checker.add("PASS", "comments-delta", detail)


def token_diff_report(before_tokens, after_tokens, max_samples=12):
    old_vals = token_values(before_tokens)
    new_vals = token_values(after_tokens)
    matcher = difflib.SequenceMatcher(None, old_vals, new_vals, autojunk=False)
    opcodes = [op for op in matcher.get_opcodes() if op[0] != "equal"]
    samples = []
    for tag, i1, i2, j1, j2 in opcodes[:max_samples]:
        old_part = format_token_sample(before_tokens[i1:i2], 24)
        new_part = format_token_sample(after_tokens[j1:j2], 24)
        old_line = before_tokens[i1].line if i1 < len(before_tokens) else "?"
        new_line = after_tokens[j1].line if j1 < len(after_tokens) else "?"
        samples.append("  %s before:%s[%s] -> after:%s[%s]" % (
            tag, old_line, old_part, new_line, new_part))
    return opcodes, samples


def check_code_diff(before_text, after_text, mode, checker, allow_new_comments):
    if before_text is None:
        checker.add("INFO", "diff", "no --before supplied; diff checks skipped")
        return
    if before_text == after_text:
        checker.add("PASS", "normalized-diff", "files are byte-identical")
        checker.add("PASS", "token-diff", "no token changes")
        return
    norm_old = re.sub(r"\s+", "", before_text)
    norm_new = re.sub(r"\s+", "", after_text)
    if norm_old == norm_new:
        checker.add("PASS", "normalized-diff",
                    "identical after removing all whitespace (whitespace-only change)")
        checker.add("PASS", "token-diff", "no token changes")
        return
    checker.add("INFO", "normalized-diff",
                "text differs after removing whitespace (non-whitespace change)")
    old_tokens = lex_abap(before_text)
    new_tokens = lex_abap(after_text)
    if mode == "tokens":
        old_cmp = parse_constructor_hashes(old_tokens)
        new_cmp = parse_constructor_hashes(new_tokens)
    else:
        old_cmp = old_tokens
        new_cmp = new_tokens
    opcodes, samples = token_diff_report(old_cmp, new_cmp)
    changed_old = sum(i2 - i1 for _, i1, i2, _, _ in opcodes)
    changed_new = sum(j2 - j1 for _, _, _, j1, j2 in opcodes)
    summary = "diff blocks=%d old_tokens=%d new_tokens=%d" % (
        len(opcodes), changed_old, changed_new)
    if samples:
        summary += "\n" + "\n".join(samples)
    if mode in ("format", "tokens"):
        if opcodes:
            checker.add("FAIL", "token-diff", summary)
        else:
            checker.add("PASS", "token-diff",
                        "token stream identical" +
                        (" (constructor <type>( normalized to #()" if mode == "tokens" else ""))
    else:
        checker.add("INFO", "token-diff", summary)
    check_comments_delta(before_text, after_text, checker, allow_new_comments)


def check_rules_files(rules_dir, skill_md, checker):
    if not rules_dir or not os.path.isdir(rules_dir):
        checker.add("INFO", "rules-files", "rules dir not found: %s" % rules_dir)
        return
    big = []
    declared_slugs = set()
    missing_slugs = []
    duplicate_slugs = []
    rule_lines = 0
    for fname in sorted(os.listdir(rules_dir)):
        if not fname.endswith(".md") or fname == "_sections.md":
            continue
        path = os.path.join(rules_dir, fname)
        if not os.path.isfile(path):
            continue
        with open(path, encoding="utf-8", errors="replace") as fh:
            text = fh.read()
        if len(text) > 15000:
            big.append("%s=%d" % (fname, len(text)))
        for lineno, line in enumerate(text.splitlines(), 1):
            if not RULE_LINE_RE.match(line):
                continue
            rule_lines += 1
            m = RULE_SLUG_DECL_RE.search(line)
            if not m:
                missing_slugs.append("%s:%d" % (fname, lineno))
                continue
            slug = m.group(1)
            if slug in declared_slugs:
                duplicate_slugs.append("%s:%d=%s" % (fname, lineno, slug))
            declared_slugs.add(slug)
    if big:
        checker.add("WARN", "rules-files",
                    "over ~15000 chars: " + ", ".join(big))
    else:
        checker.add("PASS", "rules-files", "all reference files <= 15000 chars")
    slug_problems = []
    if missing_slugs:
        slug_problems.append("missing slugs: " + ", ".join(missing_slugs[:20]))
    if duplicate_slugs:
        slug_problems.append("duplicate slugs: " + ", ".join(duplicate_slugs[:20]))
    if slug_problems:
        checker.add("FAIL", "rule-slugs", "; ".join(slug_problems))
    else:
        checker.add("PASS", "rule-slugs",
                    "all %d rule lines have unique rule slugs" % rule_lines)
    if skill_md and os.path.isfile(skill_md):
        with open(skill_md, encoding="utf-8", errors="replace") as fh:
            skill_text = fh.read()
        if len(skill_text) >= 12000:
            checker.add("WARN", "skill-md-size",
                        "SKILL.md is %d chars (limit 12000)" % len(skill_text))
        else:
            checker.add("PASS", "skill-md-size", "%d chars" % len(skill_text))

    # check rule:<slug>, file.md:line and file.md:NN references in all md files
    bad_refs = []
    files = []
    for fname in sorted(os.listdir(rules_dir)):
        if fname.endswith(".md"):
            files.append(os.path.join(rules_dir, fname))
    if skill_md and os.path.isfile(skill_md):
        files.append(skill_md)
    evals_path = os.path.join(
        os.path.dirname(os.path.normpath(rules_dir)), "evals", "evals.json")
    if os.path.isfile(evals_path):
        files.append(evals_path)
    for path in files:
        with open(path, encoding="utf-8", errors="replace") as fh:
            text = fh.read()
        for m in RULE_SLUG_REF_RE.finditer(text):
            if m.group(1) not in declared_slugs:
                bad_refs.append("%s: unknown %s" % (
                    os.path.basename(path), m.group(0)))
        for m in re.finditer(r"\b([A-Za-z0-9_-]+\.md):NN\b", text):
            bad_refs.append("%s: placeholder reference %s" % (
                os.path.basename(path), m.group(0)))
        for m in RULE_REF_RE.finditer(text):
            target_name, line_s = m.group(1), int(m.group(2))
            target = os.path.join(rules_dir, target_name)
            if not os.path.isfile(target):
                if target_name == "SKILL.md" and skill_md:
                    target = skill_md
                else:
                    bad_refs.append("%s: missing %s" % (
                        os.path.basename(path), m.group(0)))
                    continue
            with open(target, encoding="utf-8", errors="replace") as tfh:
                target_lines = tfh.read().splitlines()
            if line_s < 1 or line_s > len(target_lines):
                bad_refs.append("%s: %s out of range (%d lines)" % (
                    os.path.basename(path), m.group(0), len(target_lines)))
            elif not target_lines[line_s - 1].strip():
                bad_refs.append("%s: %s points to blank line" % (
                    os.path.basename(path), m.group(0)))
    if bad_refs:
        checker.add("FAIL", "rules-references", "; ".join(bad_refs[:20]))
    else:
        checker.add("PASS", "rules-references",
                    "all rule:<slug> and line references resolve")


def local_tag(elem):
    tag = elem.tag
    return tag.rsplit("}", 1)[-1] if "}" in tag else tag


def parse_msag(path):
    root = ET.parse(path).getroot()
    arbgb = None
    messages = {}
    for elem in root.iter():
        if local_tag(elem) == "T100A":
            for child in elem:
                if local_tag(child) == "ARBGB" and child.text:
                    arbgb = child.text.strip()
        if local_tag(elem) != "T100":
            continue
        kids = {}
        has_nested_t100 = False
        for child in elem:
            ctag = local_tag(child)
            if ctag == "T100":
                has_nested_t100 = True
            if ctag in ("SPRSL", "ARBGB", "MSGNR", "TEXT"):
                kids[ctag] = (child.text or "").strip()
        if has_nested_t100:
            continue
        if "MSGNR" in kids and "TEXT" in kids:
            key = (kids.get("SPRSL", ""), kids["MSGNR"])
            messages[key] = kids["TEXT"]
    return arbgb, messages


def count_with_args(stmt, with_idx):
    toks = stmt[with_idx + 1:]
    if not toks:
        return 0
    ctor_after = {
        "CONV", "CAST", "VALUE", "NEW", "CORRESPONDING", "REF", "EXACT",
        "COND", "SWITCH", "REDUCE", "LET", "FOR", "NEXT", "TYPE", "LIKE",
    }
    connectors = {"+", "-", "*", "/", "&&", "=", "<", ">", "<=", ">=", "<>",
                  "->", "=>", "?", ":"}
    no_break_before = {"(", ")", "#", ",", "."}
    groups = 0
    depth = 0
    in_group = False
    prev = None
    for t in toks:
        val = t.value
        up = t.up
        if val == "(":
            if depth == 0 and not in_group:
                in_group = True
            depth += 1
            prev = t
            continue
        if val == ")":
            depth = max(0, depth - 1)
            prev = t
            continue
        if depth == 0 and up in ("INTO", "DISPLAY", "TYPE"):
            break
        if depth == 0:
            if val == ",":
                prev = None
                continue
            if prev is None:
                in_group = True
            else:
                can_boundary = (
                    prev.value not in ("(", "#", ",")
                    and prev.up not in ctor_after
                    and prev.value not in connectors
                    and val not in no_break_before
                    and up not in ("TYPE", "LIKE")
                )
                if can_boundary:
                    groups += 1
                    in_group = True
        prev = t
    if in_group:
        groups += 1
    return groups


def check_msag_msgs(msag_path, before_msag_path, after_text, checker,
                    allow_msag_change):
    try:
        arbgb, messages = parse_msag(msag_path)
    except Exception as exc:  # noqa: BLE001
        checker.add("FAIL", "msag-xml", "cannot parse %s: %s" % (msag_path, exc))
        return
    checker.add("PASS", "msag-xml", "parsed %d messages%s" % (
        len(messages), " class=%s" % arbgb if arbgb else ""))
    if before_msag_path:
        try:
            _, old_messages = parse_msag(before_msag_path)
        except Exception as exc:  # noqa: BLE001
            checker.add("FAIL", "msag-compare", "cannot parse %s: %s" % (
                before_msag_path, exc))
            return
        changed = []
        removed = []
        added = []
        for key, old_text in old_messages.items():
            if key not in messages:
                removed.append("%s/%s" % key)
            elif messages[key] != old_text:
                changed.append("%s/%s" % key)
        for key in messages:
            if key not in old_messages:
                added.append("%s/%s" % key)
        details = []
        if changed:
            details.append("changed=" + ",".join(changed))
        if removed:
            details.append("removed=" + ",".join(removed))
        if added:
            details.append("added=" + ",".join(added))
        detail = "; ".join(details) if details else "no message changes"
        if (changed or removed) and not allow_msag_change:
            checker.add("FAIL", "msag-compare", detail)
        elif changed or removed:
            checker.add("WARN", "msag-compare", detail + " (allowed by flag)")
        else:
            checker.add("PASS", "msag-compare", detail)

    if after_text is None:
        return
    if not arbgb:
        checker.add("INFO", "msag-refs", "message class name not found in XML")
        return
    # map msg number -> placeholder count using ru ('R') or any language
    placeholders = {}
    for (sprsl, msgnr), text in messages.items():
        if sprsl not in ("R", "E", "") and (sprsl, msgnr) in placeholders:
            continue
        idx = [int(x) for x in re.findall(r"&([1-4])", text)]
        placeholders.setdefault(msgnr, max(idx) if idx else 0)
    tokens = lex_abap(after_text)
    stmts = split_statements(tokens)
    missing_refs = []
    placeholder_mismatches = []
    checked = 0
    for stmt in stmts:
        if not stmt:
            continue
        for i, t in enumerate(stmt):
            if t.kind != "ident" or not re.match(r"(?i)^[a-z]\d{3}$", t.value):
                continue
            if i + 2 >= len(stmt):
                continue
            if stmt[i + 1].value != "(" or not is_ident_tok(stmt[i + 2]):
                continue
            cls_name = stmt[i + 2].value
            if cls_name.upper() != arbgb.upper():
                continue
            msgnr = t.value[1:].upper()
            checked += 1
            if msgnr not in placeholders:
                missing_refs.append("line %d: %s" % (t.line, t.value))
                continue
            need = placeholders[msgnr]
            with_idx = None
            for j in range(i, len(stmt)):
                if stmt[j].up == "WITH":
                    with_idx = j
                    break
            got = count_with_args(stmt, with_idx) if with_idx is not None else 0
            if got != need:
                placeholder_mismatches.append(
                    "line %d: %s needs &1..&%s=%d args, WITH args~%d" %
                    (t.line, t.value, need, need, got))
    if missing_refs:
        checker.add("FAIL", "msag-refs",
                    "unknown message numbers: " + "; ".join(missing_refs[:20]))
    elif checked:
        checker.add("PASS", "msag-refs",
                    "%d references to %s exist in XML" % (checked, arbgb))
    else:
        checker.add("INFO", "msag-refs",
                    "no MESSAGE calls to %s found in --after" % arbgb)
    if placeholder_mismatches:
        checker.add("WARN", "msag-placeholders",
                    "; ".join(placeholder_mismatches[:20]))
    elif checked:
        checker.add("PASS", "msag-placeholders",
                    "placeholder counts match WITH argument counts")


def check_zip(zip_path, dir_path, checker):
    if not zip_path:
        return
    if not os.path.isfile(zip_path):
        checker.add("FAIL", "zip", "archive not found: %s" % zip_path)
        return
    if not dir_path:
        dir_path = zip_path[:-4] if zip_path.lower().endswith(".zip") else zip_path
    if not os.path.isdir(dir_path):
        checker.add("FAIL", "zip", "directory not found: %s" % dir_path)
        return
    try:
        zf = zipfile.ZipFile(zip_path)
    except Exception as exc:  # noqa: BLE001
        checker.add("FAIL", "zip", "cannot open %s: %s" % (zip_path, exc))
        return
    with zf:
        bad = zf.testzip()
        if bad:
            checker.add("FAIL", "zip-integrity", "corrupt entry: %s" % bad)
        else:
            checker.add("PASS", "zip-integrity",
                        "CRC check passed (%d entries)" % len(zf.infolist()))
        names = [n for n in zf.namelist() if not n.endswith("/")]
        disk = {}
        root_abs = os.path.abspath(dir_path)
        for root, dirs, files in os.walk(root_abs):
            dirs[:] = [d for d in dirs if d not in (".git", "__MACOSX")]
            for fname in files:
                if fname == ".DS_Store":
                    continue
                full = os.path.join(root, fname)
                rel = os.path.relpath(full, root_abs).replace(os.sep, "/")
                disk[rel] = full
        zmap = {n: n for n in names}
        if not (set(zmap) & set(disk)):
            base = os.path.basename(root_abs.rstrip("/"))
            if names and all(n.startswith(base + "/") for n in names):
                zmap = {n[len(base) + 1:]: n for n in names}
        missing_in_zip = sorted(set(disk) - set(zmap))
        extra_in_zip = sorted(set(zmap) - set(disk))
        content_diff = []
        for rel in sorted(set(disk) & set(zmap)):
            with open(disk[rel], "rb") as fh:
                if fh.read() != zf.read(zmap[rel]):
                    content_diff.append(rel)
        probs = []
        if missing_in_zip:
            probs.append("missing in zip: " + ",".join(missing_in_zip[:10]))
        if extra_in_zip:
            probs.append("extra in zip: " + ",".join(extra_in_zip[:10]))
        if content_diff:
            probs.append("content differs: " + ",".join(content_diff[:10]))
        if probs:
            checker.add("FAIL", "zip-content", "; ".join(probs))
        else:
            checker.add("PASS", "zip-content",
                        "all %d files byte-identical to %s" % (
                            len(disk), os.path.basename(root_abs)))
        if disk:
            newest_rel = max(disk, key=lambda rel: os.path.getmtime(disk[rel]))
            newest_mtime = os.path.getmtime(disk[newest_rel])
            zip_mtime = os.path.getmtime(zip_path)
            if zip_mtime + 1.0 < newest_mtime:
                checker.add("FAIL", "zip-mtime",
                            "zip is older than %s by %.1fs (archive not rebuilt after latest edit)" %
                            (newest_rel, newest_mtime - zip_mtime))
            else:
                checker.add("PASS", "zip-mtime",
                            "zip is not older than newest file (%s)" % newest_rel)


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Read-only ABAP change verifier")
    parser.add_argument("--after", help="current .abap file after changes")
    parser.add_argument("--before", help="snapshot of the .abap file before changes")
    parser.add_argument("--mode", choices=("refactor", "format", "tokens"),
                        default="refactor",
                        help="refactor: token diff informational; "
                             "format: token stream must match exactly; "
                             "tokens: token stream must match after <type>( -> #( normalization")
    parser.add_argument("--zip", help="paired .zip archive")
    parser.add_argument("--dir", help="package directory to compare with --zip "
                                      "(default: zip path without .zip)")
    parser.add_argument("--msag", help=".msag.xml of the message class")
    parser.add_argument("--before-msag", help="snapshot of .msag.xml before changes")
    parser.add_argument("--rules-dir", default=DEFAULT_RULES_DIR)
    parser.add_argument("--skill-md", default=DEFAULT_SKILL_MD)
    parser.add_argument("--no-rules-check", action="store_true")
    parser.add_argument("--max-len", type=int, default=120)
    parser.add_argument("--strict-len", action="store_true")
    parser.add_argument("--allow-new-comments", action="store_true")
    parser.add_argument("--allow-msag-change", action="store_true")
    parser.add_argument("--out", help="write the report to this path as well")
    parser.add_argument("--snapshot",
                        help="copy --after raw bytes to this path (before edits)")
    parser.add_argument("--snapshot-msag",
                        help="copy --msag raw bytes to this path (before edits)")
    parser.add_argument("--quiet", action="store_true",
                        help="print only WARN/FAIL and RESULT")
    args = parser.parse_args(argv)

    if not args.after and not args.zip and not args.before_msag and not args.msag and not args.snapshot and not args.snapshot_msag:
        parser.error("nothing to check: pass --after/--before and/or --zip/--msag")

    checker = Checker(quiet=args.quiet)

    def is_agent_work_path(path):
        norm = os.path.abspath(path).replace(os.sep, "/")
        return "/.agent-work/" in norm

    def save_snapshot(src, dst, label):
        if not src or not os.path.isfile(src):
            checker.add("FAIL", label, "source not found: %s" % src)
            return
        if not is_agent_work_path(dst):
            checker.add("FAIL", label,
                        "snapshot path must be under .agent-work/: %s" % dst)
            return
        if os.path.abspath(src) == os.path.abspath(dst):
            checker.add("FAIL", label, "source and snapshot are the same path")
            return
        parent = os.path.dirname(os.path.abspath(dst))
        if parent:
            os.makedirs(parent, exist_ok=True)
        with open(src, "rb") as fh:
            data = fh.read()
        with open(dst, "wb") as fh:
            fh.write(data)
        checker.add("PASS", label, "%s -> %s (%d bytes)" % (
            os.path.basename(src), dst, len(data)))

    if args.snapshot:
        save_snapshot(args.after, args.snapshot, "snapshot")
    if args.snapshot_msag:
        save_snapshot(args.msag, args.snapshot_msag, "snapshot-msag")

    after_text = None
    before_text = None
    if args.after:
        if not os.path.isfile(args.after):
            checker.add("FAIL", "input", "file not found: %s" % args.after)
        else:
            raw = open(args.after, "rb").read()
            try:
                after_text = raw.decode("utf-8")
                checker.add("PASS", "encoding", "valid UTF-8")
            except UnicodeDecodeError as exc:
                checker.add("FAIL", "encoding", "not valid UTF-8: %s" % exc)
                after_text = raw.decode("utf-8", errors="replace")
            if after_text is not None:
                check_encoding_and_style(after_text, checker, args.max_len,
                                         args.strict_len)
                tokens = lex_abap(after_text)
                stmts = split_statements(tokens)
                check_block_balance(stmts, checker)
                check_methods_and_locals(stmts, checker)
                check_forbidden_glue(after_text, checker)
                check_broken_operator(stmts, checker, args.after)
                check_generic_table_index_op(stmts, checker, args.after)
                check_formal_param_builtin_length(stmts, checker, args.after)
    if args.before:
        if not os.path.isfile(args.before):
            checker.add("FAIL", "input", "before file not found: %s" % args.before)
        else:
            before_text = open(args.before, "rb").read().decode("utf-8", errors="replace")
    if args.after and os.path.isfile(args.after):
        check_code_diff(before_text, after_text, args.mode, checker,
                        args.allow_new_comments)
    if not args.no_rules_check:
        check_rules_files(args.rules_dir, args.skill_md, checker)
    if args.msag:
        check_msag_msgs(args.msag, args.before_msag, after_text, checker,
                        args.allow_msag_change)
    check_zip(args.zip, args.dir, checker)

    out_ok = bool(args.out)
    if args.out:
        if not is_agent_work_path(args.out):
            checker.add("FAIL", "out",
                        "--out path must be under .agent-work/: %s" % args.out)
            out_ok = False
        elif os.path.abspath(args.out) in {
                os.path.abspath(p) for p in (args.after, args.before, args.msag,
                                             args.before_msag, args.snapshot,
                                             args.snapshot_msag) if p}:
            checker.add("FAIL", "out", "--out must not overwrite an input file")
            out_ok = False

    report = checker.render()
    print(report)
    if out_ok:
        out_dir = os.path.dirname(os.path.abspath(args.out))
        if out_dir:
            os.makedirs(out_dir, exist_ok=True)
        with open(args.out, "w", encoding="utf-8") as fh:
            fh.write(report + "\n")
    return 1 if checker.has_fail() else 0


if __name__ == "__main__":
    sys.exit(main())
