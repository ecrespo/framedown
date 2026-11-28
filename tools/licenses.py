"""License gate (constitution Art. 3, REQ-PKG-004).

Checks every installed distribution's license metadata against the allow-list and exits 1
when a package is denied (copyleft) or unknown (no usable metadata and no override).

Usage: python tools/licenses.py [--ignore NAME ...]
"""

import argparse
import re
import sys
from collections.abc import Iterable
from enum import Enum
from importlib.metadata import distributions

ALLOWED = (
    "apache",
    "mit",
    "bsd",
    "isc",
    "psf",
    "python software foundation",
    "mpl-2.0",
    "mozilla public license 2.0",
    "ofl",
    "open font license",
    "unlicense",
    "zlib",
    "hpnd",
    "historical permission notice",
    "cc0",
    "0bsd",
    "public domain",
)
DENIED = re.compile(r"\b(a?gpl|lgpl|gnu (affero |lesser )?general public)", re.IGNORECASE)

# Packages whose metadata lacks a usable license field (verified manually from their repositories).
OVERRIDES: dict[str, str] = {
    "framedown": "Apache-2.0",
}


class Verdict(Enum):
    ALLOWED = "allowed"
    DENIED = "denied"
    UNKNOWN = "unknown"


def _classify_text(text: str) -> Verdict:
    if DENIED.search(text):
        return Verdict.DENIED
    lowered = text.lower()
    parts = [p for p in re.split(r"\s+(?:or|and)\s+|[;,/]|\bwith\b", lowered) if p.strip()]
    if parts and all(any(a in part for a in ALLOWED) for part in parts):
        return Verdict.ALLOWED
    return Verdict.UNKNOWN


def classify(expression: str | None, classifiers: Iterable[str]) -> Verdict:
    texts = []
    if expression and len(expression) < 200:  # long values are full license texts
        texts.append(expression)
    texts += [c.split("::")[-1].strip() for c in classifiers if c.startswith("License ::")]
    texts = [t for t in texts if t and t.lower() not in {"osi approved", "unknown"}]
    if not texts:
        return Verdict.UNKNOWN
    verdicts = {_classify_text(t) for t in texts}
    if Verdict.DENIED in verdicts:
        return Verdict.DENIED
    if Verdict.ALLOWED in verdicts:
        return Verdict.ALLOWED
    return Verdict.UNKNOWN


def check(
    dists: Iterable[tuple[str, str | None, list[str]]], overrides: dict[str, str] | None = None
) -> dict[str, Verdict]:
    overrides = OVERRIDES if overrides is None else overrides
    problems: dict[str, Verdict] = {}
    for name, expression, classifiers in dists:
        key = name.lower()
        if key in overrides:
            verdict = classify(overrides[key], [])
        else:
            verdict = classify(expression, classifiers)
        if verdict is not Verdict.ALLOWED:
            problems[key] = verdict
    return problems


def installed() -> list[tuple[str, str | None, list[str]]]:
    out = []
    for dist in distributions():
        meta = dist.metadata
        expression = meta.get("License-Expression") or meta.get("License")
        out.append((meta["Name"], expression, meta.get_all("Classifier") or []))
    return out


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ignore", nargs="*", default=[], help="distribution names to skip")
    args = parser.parse_args(argv)
    ignore = {n.lower() for n in args.ignore}
    problems = {k: v for k, v in check(installed()).items() if k not in ignore}
    for name, verdict in sorted(problems.items()):
        print(f"{verdict.value:<8} {name}", file=sys.stderr)
    if problems:
        return 1
    print("OK: all installed distributions have allowed licenses.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
