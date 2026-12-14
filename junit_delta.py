"""Compare JUnit XML reports without printing failure logs."""
import argparse
import json
from pathlib import Path
import sys
import xml.etree.ElementTree as ET

BAD = {"failed", "error"}
LIMIT = 32 * 1024 * 1024


def tag(node):
    return node.tag.rsplit("}", 1)[-1]


def read_report(path):
    with Path(path).open("rb") as stream:
        raw = stream.read(LIMIT + 1)
    if len(raw) > LIMIT:
        raise ValueError("report exceeds 32 MiB")
    source = raw.decode("utf-8-sig")
    if "<!DOCTYPE" in source or "\x00" in source:
        raise ValueError("DTD or non-text input is unsupported")
    root = ET.fromstring(source)
    if tag(root) not in {"testsuite", "testsuites"}:
        raise ValueError("expected testsuite or testsuites")
    cases = {}
    for case in root.iter():
        if tag(case) != "testcase":
            continue
        key = (case.get("classname", ""), case.get("name", ""))
        if not key[1].strip():
            raise ValueError("testcase missing name")
        if key in cases:
            raise ValueError(f"ambiguous duplicate testcase {key!r}")
        children = {tag(child) for child in case}
        cases[key] = next((status for marker, status in
                           [("error", "error"), ("failure", "failed"), ("skipped", "skipped")]
                           if marker in children), "passed")
    if not cases:
        raise ValueError("no testcases found")
    return cases


def compare(base, head):
    changes = []
    for key in sorted(base.keys() | head.keys()):
        old, new = base.get(key), head.get(key)
        if new in BAD:
            kind = "persistent" if old in BAD else "regression"
        elif new is None:
            kind = "missing"
        elif old in BAD and new == "passed":
            kind = "fixed"
        elif new == "skipped" and old != new:
            kind = "newly skipped"
        elif old is None:
            kind = "added"
        elif old == "skipped" and new == "passed":
            kind = "resumed"
        else:
            continue
        changes.append(dict(kind=kind, classname=key[0], name=key[1], before=old, after=new))
    return dict(baseline=len(base), current=len(head), changes=changes)


def markdown(report, limit):
    rows = report["changes"]
    def cell(s):
        return "<code>" + "".join(c if c.isalnum() or c in " ._-" else f"&#{ord(c)};"
                                  for c in " ".join(s.split())) + "</code>"
    lines = ["## JUnit delta", "",
             f"Tests: {report['baseline']} → {report['current']}", ""]
    for kind in ("regression", "persistent", "missing", "newly skipped", "fixed", "resumed", "added"):
        group = [r for r in rows if r["kind"] == kind]
        if not group:
            continue
        lines += [f"### {kind.capitalize()} ({len(group)})", "",
                  "| Class | Test | Before | After |", "|---|---|---|---|"]
        for r in group[:limit]:
            lines.append(f"| {cell(r['classname'])} | {cell(r['name'])} | "
                         f"{r['before'] or '—'} | {r['after'] or '—'} |")
        if len(group) > limit:
            lines += ["", f"{len(group)-limit} more in this group. Use JSON for all rows."]
        lines.append("")
    if not rows:
        lines.append("No changes or failures.")
    return "\n".join(lines).rstrip()


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("baseline")
    parser.add_argument("current")
    parser.add_argument("--json", action="store_true", help="emit complete machine-readable output")
    parser.add_argument("--strict", action="store_true", help="also fail on missing or newly skipped tests")
    parser.add_argument("--limit", type=int, default=20, help="Markdown rows per group")
    args = parser.parse_args(argv)
    if args.limit < 1:
        parser.error("--limit must be positive")
    try:
        result = compare(read_report(args.baseline), read_report(args.current))
    except (OSError, ValueError, ET.ParseError) as exc:
        print(f"Invalid report: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(result, indent=2) if args.json else markdown(result, args.limit))
    blockers = {"regression"}
    if args.strict:
        blockers.update({"missing", "newly skipped"})
    return int(any(r["kind"] in blockers for r in result["changes"]))


if __name__ == "__main__":
    sys.exit(main())
