"""T-601 — code step ranges (REQ-FMT-013)."""

import pytest

from framedown.parse.elements import extract_elements

CODE = '```python {steps="1-2,4-4"}\na = 1\nb = 2\n\nprint(a + b)\n```\n'


def _extract(text: str):  # type: ignore[no-untyped-def]
    return extract_elements(text, scene_id="s1", first_line=10, file="v.md")


@pytest.mark.req("REQ-FMT-013")
def test_steps_are_parsed_in_order() -> None:
    result = _extract(CODE)
    [code] = result.elements
    assert code.code is not None
    assert code.code.lang == "python"
    assert code.code.steps == [(1, 2), (4, 4)]
    assert "steps" not in code.attrs
    assert result.diagnostics == []


@pytest.mark.req("REQ-FMT-013")
@pytest.mark.parametrize("steps", ["1-5", "0-1", "3-2", "a-b", "2-"])
def test_bad_ranges_fail_with_e007(steps: str) -> None:
    result = _extract(f'```python {{steps="{steps}"}}\na = 1\nb = 2\n```\n')
    [diag] = result.diagnostics
    assert (diag.code, diag.line) == ("FD-E007", 10)
    assert result.elements[0].code.steps == []  # type: ignore[union-attr]


def test_single_line_step() -> None:
    assert _extract('```js {steps="2,1-1"}\nx\ny\n```\n').elements[0].code.steps == [(2, 2), (1, 1)]  # type: ignore[union-attr]
