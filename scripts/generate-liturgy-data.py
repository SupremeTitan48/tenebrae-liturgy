#!/usr/bin/env python3
"""Generate lib/SanctoraleData.js from romcal's calendar data.

romcal (https://github.com/romcal/romcal, MIT, Copyright (c) 2018 Julian
Pereira) publishes the General Roman Calendar and national calendars as
npm packages. This script reads the English builds of those packages as
*data*: it parses the object literals in the files and never runs their
JavaScript. The generated file is committed, so the shell needs neither
Node nor romcal.

    npm install --ignore-scripts @romcal/calendar.general-roman@3.0.0-dev.144 \\
        @romcal/calendar.united-states@3.0.0-dev.144
    scripts/generate-liturgy-data.py --romcal node_modules/@romcal

Only fixed-date and named-rule celebrations are taken from romcal; the
Proper of Time (seasons, Sundays, Easter cycle) is computed in
lib/LiturgicalCalendar.js.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent  # the extension folder
OUT = REPO / "lib" / "SanctoraleData.js"
VERSION = "3.0.0-dev.144"
CALENDARS = {
    "general": "calendar.general-roman",
    "united-states": "calendar.united-states",
}
# romcal precedence names end in the General Norms (GNLY 59) table number,
# sometimes with a letter for a sub-case (PROPER_MEMORIAL_11B).
PRECEDENCE_NAME = re.compile(r"^[A-Z_]+_(\d+)[A-Z]?$")
# Typos in romcal's English names.
NAME_FIXES = {
    "The Commemoration of All the Faithful Departed (All Soul\u2019s Day)":
        "The Commemoration of All the Faithful Departed (All Souls\u2019 Day)",
}
RANK = {3: "solemnity", 4: "solemnity", 2: "solemnity", 5: "feast", 7: "feast", 8: "feast",
        10: "memorial", 11: "memorial", 12: "optional"}


class Literal:
    """A small parser for the JSON-like object literals in romcal's builds:
    unquoted keys, double-quoted strings, numbers, !0/!1 booleans."""

    TOKEN = re.compile(r'\s*(?:(?P<str>"(?:[^"\\]|\\.)*")|(?P<num>-?\d+(?:\.\d+)?)|(?P<bool>!0|!1)'
                       r'|(?P<ident>[A-Za-z_$][\w$]*)|(?P<punct>[{}\[\]:,]))')

    def __init__(self, text: str, pos: int):
        self.text, self.pos = text, pos

    def token(self):
        m = self.TOKEN.match(self.text, self.pos)
        if not m:
            raise ValueError(f"unexpected input at {self.pos}: {self.text[self.pos:self.pos + 40]!r}")
        self.pos = m.end()
        kind = m.lastgroup
        return kind, m.group(kind)

    def peek(self):
        save = self.pos
        tok = self.token()
        self.pos = save
        return tok

    @staticmethod
    def string(tok: str) -> str:
        # JS allows \xHH and \' escapes; JSON does not.
        tok = re.sub(r"\\x([0-9A-Fa-f]{2})", r"\\u00\1", tok).replace("\\'", "'")
        return json.loads(tok)

    def value(self):
        kind, tok = self.token()
        if kind == "str":
            return self.string(tok)
        if kind == "num":
            return float(tok) if "." in tok else int(tok)
        if kind == "bool":
            return tok == "!0"
        if kind == "ident":
            return {"null": None, "true": True, "false": False}.get(tok, tok)
        if tok == "{":
            out = {}
            while True:
                kind, key = self.token()
                if key == "}":
                    return out
                if key == ",":
                    continue
                out[self.string(key) if kind == "str" else key] = (self.token(), self.value())[1]
        if tok == "[":
            out = []
            while True:
                if self.peek()[1] == "]":
                    self.token()
                    return out
                out.append(self.value())
                if self.token()[1] == "]":
                    return out
        raise ValueError(f"unexpected {tok!r} at {self.pos}")


def read_object(text: str, marker: str):
    i = text.index(marker) + len(marker) - 1
    return Literal(text, i).value()


def calendar(path: Path) -> list[dict]:
    text = path.read_text(encoding="utf-8")
    inputs = read_object(text, "inputs:{")
    names = read_object(text, "names:{")
    out = []
    for cid, defs in inputs.items():
        merged: dict = {}
        for d in defs:
            merged.update(d)
        if merged.get("drop"):
            continue
        m = PRECEDENCE_NAME.match(merged.get("precedence", ""))
        prec = int(m.group(1)) if m else None
        if prec not in RANK:
            raise SystemExit(f"{path}: {cid}: unknown precedence {merged.get('precedence')!r}")
        date = merged.get("dateDef", {})
        name = names.get(merged.get("customLocaleId", cid)) or names.get(cid)
        if not name:
            raise SystemExit(f"{path}: {cid}: no English name")
        name = NAME_FIXES.get(name, name)
        # The Assumption is tagged as a Proper of Time solemnity (2) in
        # romcal; in the General Norms it is a solemnity of the saints (3).
        prec = max(prec, 3)
        entry = {"id": cid, "name": name, "precedence": prec, "rank": RANK[prec]}
        if "month" in date and "date" in date and len(date) == 2:
            entry["month"], entry["day"] = date["month"], date["date"]
        elif "dateFn" in date and len(date) == 1:
            entry["rule"] = date["dateFn"]
        elif "month" in date and "dayOfWeek" in date:
            entry["month"], entry["dayOfWeek"], entry["nth"] = date["month"], date["dayOfWeek"], date.get("nthWeekInMonth")
            if entry["nth"] is None:
                raise SystemExit(f"{path}: {cid}: unsupported dateDef {date}")
        else:
            raise SystemExit(f"{path}: {cid}: unsupported dateDef {date}")
        colors = merged.get("colors")
        if colors:
            entry["color"] = (colors[0] if isinstance(colors, list) else colors).lower()
        exceptions = merged.get("dateExceptions") or []
        for exc in exceptions if isinstance(exceptions, list) else [exceptions]:
            entry.setdefault("exceptions", []).append(exc)
        out.append(entry)
    out.sort(key=lambda e: (e.get("month", 99), e.get("day", 99), e["precedence"], e["id"]))
    return out


def render(data: dict) -> str:
    def entries(items):
        return ",\n".join("  " + json.dumps(e, ensure_ascii=False, sort_keys=True, separators=(",", ":")) for e in items)
    body = "{\n" + ",\n".join(f" {json.dumps(k)}: [\n{entries(v)}\n ]" for k, v in data.items()) + "\n}"
    return f"""// Generated by scripts/generate-liturgy-data.py from romcal {VERSION}. Do not edit.
//
// Celebrations of the Proper of Saints (fixed dates and a few named rules)
// for the General Roman Calendar and the calendar of the United States.
// Source data: romcal, https://github.com/romcal/romcal
// MIT License, Copyright (c) 2018 Julian Pereira. Full text: lib/LICENSE-romcal.
.pragma library

var calendars = {body};
"""


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--romcal", type=Path, required=True, help="directory holding the @romcal/calendar.* packages")
    ap.add_argument("--check", action="store_true", help="fail if the committed file differs")
    args = ap.parse_args()
    data = {key: calendar(args.romcal / pkg / "cjs" / "en.js") for key, pkg in CALENDARS.items()}
    text = render(data)
    if args.check:
        if OUT.read_text(encoding="utf-8") != text:
            print(f"{OUT.relative_to(REPO)} is out of date; run {Path(__file__).name}", file=sys.stderr)
            return 1
        return 0
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(text, encoding="utf-8")
    print(f"wrote {OUT.relative_to(REPO)}: " + ", ".join(f"{k} {len(v)}" for k, v in data.items()))
    return 0


if __name__ == "__main__":
    sys.exit(main())
