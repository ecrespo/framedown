"""Traceability check: every MUST requirement of a shipped phase is cited by a test (Art. 2).

Usage: python tools/traceability.py --phase 1 [--prd specs/prd/framedown.md] [--tests tests]
"""

import argparse
import ast
import re
import sys
from dataclasses import dataclass
from pathlib import Path

_ROW = re.compile(r"^\|\s*(REQ-[A-Z0-9]+-\d{3})\s*\|\s*(MUST|SHOULD|COULD)\s*\|\s*(\d+[a-z]?)\s*\|")


def phase_key(label: str | int) -> tuple[int, str]:
    """Order phases: 2 < 2b < 3."""
    match = re.fullmatch(r"(\d+)([a-z]?)", str(label).strip())
    if not match:
        raise ValueError(f"invalid phase label {label!r}")
    return int(match[1]), match[2]


@dataclass(frozen=True)
class Requirement:
    id: str
    priority: str
    phase: int | str


def parse_prd(path: Path) -> list[Requirement]:
    reqs: list[Requirement] = []
    for line in path.read_text(encoding="utf-8").splitlines():
        match = _ROW.match(line.strip())
        if match:
            label = match[3]
            reqs.append(Requirement(match[1], match[2], int(label) if label.isdigit() else label))
    return reqs


def _is_req_marker(node: ast.Call) -> bool:
    func = node.func
    return isinstance(func, ast.Attribute) and func.attr == "req"


def find_req_markers(tests_dir: Path) -> dict[str, list[str]]:
    found: dict[str, list[str]] = {}
    for path in sorted(tests_dir.rglob("*.py")):
        tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        rel = str(path.relative_to(tests_dir))
        for node in ast.walk(tree):
            if isinstance(node, ast.Call) and _is_req_marker(node):
                for arg in node.args:
                    if isinstance(arg, ast.Constant) and isinstance(arg.value, str):
                        files = found.setdefault(arg.value, [])
                        if rel not in files:
                            files.append(rel)
    return found


def shipped(req: Requirement, phase: int | str) -> bool:
    return phase_key(req.phase) <= phase_key(phase)


def missing_musts(reqs: list[Requirement], covered: set[str], phase: int | str) -> list[str]:
    return sorted(r.id for r in reqs if r.priority == "MUST" and shipped(r, phase) and r.id not in covered)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--phase", required=True, help="highest shipped phase (e.g. 1, 2b)")
    parser.add_argument("--prd", type=Path, default=Path("specs/prd/framedown.md"))
    parser.add_argument("--tests", type=Path, default=Path("tests"))
    args = parser.parse_args(argv)
    reqs = parse_prd(args.prd)
    markers = find_req_markers(args.tests)
    missing = missing_musts(reqs, set(markers), args.phase)
    shipped_reqs = [r for r in reqs if shipped(r, args.phase)]
    for req in shipped_reqs:
        tests = ", ".join(markers.get(req.id, [])) or "—"
        print(f"{req.id:<16} {req.priority:<6} P{req.phase}  {tests}")
    if missing:
        print(f"\nMUST requirements without a test (phase ≤ {args.phase}):", file=sys.stderr)
        for rid in missing:
            print(f"  {rid}", file=sys.stderr)
        return 1
    print(f"\nOK: {sum(r.priority == 'MUST' for r in shipped_reqs)} MUST requirements traced.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
