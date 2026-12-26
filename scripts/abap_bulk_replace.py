#!/usr/bin/env python3
"""Proposal generator for bulk mechanical ABAP identifier renames.

Reads an abapGit .abap file (UTF-8 + LF), renames exact identifier tokens
(case-insensitive, including components separated by '-' or '~'), skips
comments and string literals, and prints a unified diff. The working source
file is never modified: proposed content is written only to --out-dir, which
must live under a .agent-work/ directory. Apply the proposal with the editor
(Edit/Write) after reviewing the diff.

Exit code 0 = proposal generated (all renames matched), 1 = FAIL.
No network access, Python 3.9+, standard library only.
"""
from __future__ import annotations

import argparse
import bisect
import difflib
import os
import re
import sys


IDENT_PART_SEP = ("-", "~")
IDENT_RE = re.compile(r"^[A-Za-z_/][A-Za-z0-9_/]*$")
MULTI_OPS = ("->", "=>", "<=", ">=", "<>", "&&", "+=", "-=", "*=", "/=", "**")
IDENT_START = set("ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz_/")
IDENT_BODY = IDENT_START | set("0123456789~")


def line_starts(text):
    starts = [0]
    for i, ch in enumerate(text):
        if ch == "\n":
            starts.append(i + 1)
    return starts


def offset_to_line(starts, offset):
    return bisect.bisect_right(starts, offset)


def lex_abap_with_positions(text):
    """Yield (kind, start, end, value) tokens; kinds: comment, str, ident, num, op, punct."""
    tokens = []
    i = 0
    n = len(text)
    at_line_start = True
    while i < n:
        c = text[i]
        if c == "\n":
            i += 1
            at_line_start = True
            continue
        if c in " \t\r":
            i += 1
            continue
        if at_line_start and c == "*":
            j = text.find("\n", i)
            j = n if j < 0 else j
            tokens.append(("comment", i, j, text[i:j]))
            i = j
            continue
        if c == '"':
            j = text.find("\n", i)
            j = n if j < 0 else j
            tokens.append(("comment", i, j, text[i:j]))
            i = j
            continue
        at_line_start = False
        if c in ("'", "`"):
            quote = c
            j = i + 1
            while j < n:
                if text[j] == quote:
                    if quote == "'" and j + 1 < n and text[j + 1] == "'":
                        j += 2
                        continue
                    j += 1
                    break
                j += 1
            tokens.append(("str", i, j, text[i:j]))
            i = j
            continue
        if c == "|":
            j = i + 1
            while j < n:
                ch = text[j]
                if ch == "\\" and j + 1 < n:
                    j += 2
                    continue
                if ch == "|":
                    j += 1
                    break
                j += 1
            tokens.append(("str", i, j, text[i:j]))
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
            tokens.append(("num", i, j, text[i:j]))
            i = j
            continue
        if c in IDENT_START:
            j = i + 1
            while j < n:
                ch = text[j]
                if ch in IDENT_BODY:
                    j += 1
                    continue
                if ch == "-" and j + 1 < n and (text[j + 1].isalnum() or text[j + 1] == "_"):
                    j += 1
                    continue
                break
            tokens.append(("ident", i, j, text[i:j]))
            i = j
            continue
        matched_op = None
        for op in MULTI_OPS:
            if text.startswith(op, i):
                matched_op = op
                break
        if matched_op:
            tokens.append(("op", i, i + len(matched_op), matched_op))
            i += len(matched_op)
            continue
        tokens.append(("punct", i, i + 1, c))
        i += 1
    return tokens


def split_ident_parts(name):
    """Split an ABAP ident token into (separator_before, part) pairs."""
    parts = []
    cur = []
    sep = ""
    for ch in name:
        if ch in IDENT_PART_SEP:
            parts.append((sep, "".join(cur)))
            sep = ch
            cur = []
        else:
            cur.append(ch)
    parts.append((sep, "".join(cur)))
    return parts


def parse_renames(items):
    renames = {}
    for item in items:
        if "=" not in item:
            raise ValueError("--rename ожидает OLD=NEW: %s" % item)
        old, new = item.split("=", 1)
        if not IDENT_RE.match(old) or not IDENT_RE.match(new):
            raise ValueError("некорректный идентификатор в --rename: %s" % item)
        key = old.upper()
        if old.upper() == new.upper():
            raise ValueError("--rename OLD=NEW совпадает: %s" % item)
        if key in renames and renames[key][1] != new:
            raise ValueError("противоречивые --rename для %s" % old)
        renames[key] = (old, new)
    if not renames:
        raise ValueError("нужен хотя бы один --rename OLD=NEW")
    return renames


def parse_lines(spec):
    if spec is None:
        return None
    m = re.match(r"^(\d+)-(\d+)$", spec)
    if not m:
        raise ValueError("--lines ожидает A-B: %s" % spec)
    lo, hi = int(m.group(1)), int(m.group(2))
    if lo < 1 or hi < lo:
        raise ValueError("некорректный диапазон --lines: %s" % spec)
    return lo, hi


def apply_renames(text, renames, line_range):
    starts = line_starts(text)
    edits = []
    counts = {key: 0 for key in renames}
    for kind, start, end, value in lex_abap_with_positions(text):
        if kind != "ident":
            continue
        tok_line = offset_to_line(starts, start)
        if line_range and not (line_range[0] <= tok_line <= line_range[1]):
            continue
        parts = split_ident_parts(value)
        rebuilt = []
        changed = False
        for sep, part in parts:
            key = part.upper()
            if key in renames:
                new_part = renames[key][1]
                counts[key] += 1
                changed = True
                rebuilt.append(sep + new_part)
            else:
                rebuilt.append(sep + part)
        if changed:
            edits.append((start, end, "".join(rebuilt)))
    if not edits:
        return text, counts
    out = []
    cursor = 0
    for start, end, new_value in edits:
        out.append(text[cursor:start])
        out.append(new_value)
        cursor = end
    out.append(text[cursor:])
    return "".join(out), counts


def check_out_dir(out_dir, src_path):
    abs_out = os.path.abspath(out_dir)
    components = abs_out.replace("\\", "/").split("/")
    if ".agent-work" not in components:
        raise ValueError("--out-dir должен находиться под .agent-work/: %s" % out_dir)
    target = os.path.join(abs_out, os.path.basename(src_path))
    if os.path.abspath(target) == os.path.abspath(src_path):
        raise ValueError("--out-dir совпадает с каталогом исходника")
    if os.path.realpath(abs_out) == os.path.realpath(os.path.dirname(os.path.abspath(src_path))):
        raise ValueError("--out-dir совпадает с каталогом исходника")
    return abs_out, target


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Предложение механической замены идентификаторов в .abap (исходник не меняется)."
    )
    parser.add_argument("--file", required=True, help="абсолютный путь к .abap")
    parser.add_argument("--rename", action="append", default=[],
                        help="OLD=NEW, можно повторять")
    parser.add_argument("--lines", help="ограничить замену диапазоном строк A-B (включительно)")
    parser.add_argument("--out-dir", help="каталог под .agent-work/ для предложенного файла; без него только diff")
    args = parser.parse_args(argv)

    src_path = os.path.abspath(args.file)
    try:
        renames = parse_renames(args.rename)
        line_range = parse_lines(args.lines)
        with open(src_path, "rb") as handle:
            raw = handle.read()
        try:
            text = raw.decode("utf-8")
        except UnicodeDecodeError as exc:
            raise ValueError("файл не в UTF-8: %s" % exc)
        if "\r" in text:
            raise ValueError("файл содержит CR; ожидается LF: %s" % src_path)
        proposed, counts = apply_renames(text, renames, line_range)
        unused = [old for key, (old, _) in renames.items() if counts[key] == 0]
        for key, (old, new) in renames.items():
            print("INFO rename %s -> %s: matches=%d" % (old, new, counts[key]))
        if unused:
            raise ValueError("нет совпадений для: %s" % ", ".join(unused))
        if proposed == text:
            raise ValueError("замены не изменили файл")

        out_target = None
        if args.out_dir:
            abs_out, out_target = check_out_dir(args.out_dir, src_path)
            os.makedirs(abs_out, exist_ok=True)
            with open(out_target, "w", encoding="utf-8", newline="") as handle:
                handle.write(proposed)

        diff = difflib.unified_diff(
            text.splitlines(keepends=True),
            proposed.splitlines(keepends=True),
            fromfile=src_path,
            tofile=out_target if out_target else src_path + " (proposed, dry-run)",
        )
        sys.stdout.writelines(diff)
        if not diff:
            sys.stdout.write("\n")
        total = sum(counts.values())
        print("SUMMARY replacements=%d files=1 proposed=%s" % (
            total, out_target if out_target else "(dry-run, nothing written)"))
        print("RESULT: PASS")
        return 0
    except (OSError, ValueError) as exc:
        print("FAIL: %s" % exc)
        print("RESULT: FAIL")
        return 1


if __name__ == "__main__":
    sys.exit(main())
