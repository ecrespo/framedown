"""REQ-PKG-004: dependency licenses are checked against the allow-list."""

import pytest

from tools.licenses import Verdict, classify, check


@pytest.mark.req("REQ-PKG-004")
@pytest.mark.parametrize(
    ("expression", "classifiers"),
    [
        ("Apache-2.0", []),
        ("MIT", []),
        ("BSD-3-Clause", []),
        (None, ["License :: OSI Approved :: MIT License"]),
        ("PSF-2.0", []),
        ("MPL-2.0", []),
        ("Apache-2.0 OR BSD-3-Clause", []),
        (None, ["License :: OSI Approved :: ISC License (ISCL)"]),
    ],
)
def test_allowed_licenses(expression: str | None, classifiers: list[str]) -> None:
    assert classify(expression, classifiers) is Verdict.ALLOWED


@pytest.mark.req("REQ-PKG-004")
@pytest.mark.parametrize(
    ("expression", "classifiers"),
    [
        ("GPL-3.0-or-later", []),
        ("AGPL-3.0", []),
        (None, ["License :: OSI Approved :: GNU General Public License v3 (GPLv3)"]),
        ("MIT AND GPL-2.0", []),
    ],
)
def test_denied_licenses(expression: str | None, classifiers: list[str]) -> None:
    assert classify(expression, classifiers) is Verdict.DENIED


@pytest.mark.req("REQ-PKG-004")
def test_unknown_license_without_metadata() -> None:
    assert classify(None, []) is Verdict.UNKNOWN
    assert classify("Proprietary", []) is Verdict.UNKNOWN


@pytest.mark.req("REQ-PKG-004")
def test_check_reports_violations_and_honours_overrides() -> None:
    dists = [
        ("good", "MIT", []),
        ("bad", "GPL-3.0", []),
        ("mystery", None, []),
        ("known", None, []),
    ]
    problems = check(dists, overrides={"known": "BSD-3-Clause"})
    assert problems == {"bad": Verdict.DENIED, "mystery": Verdict.UNKNOWN}
