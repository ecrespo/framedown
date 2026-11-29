"""Property: splitting is the inverse of joining scenes with separators (REQ-FMT-004)."""

import pytest
from hypothesis import given
from hypothesis import strategies as st

from framedown.parse.scenes import split_scenes

line = st.text(
    alphabet=st.characters(blacklist_categories=("Cs",), blacklist_characters="\r\n`~-"), max_size=20
)
scene = st.lists(line, min_size=1, max_size=5).map("\n".join).filter(lambda s: s.strip() != "")


@pytest.mark.req("REQ-FMT-004")
@given(st.lists(scene, min_size=1, max_size=8))
def test_split_inverts_join(scenes: list[str]) -> None:
    body = "\n---\n".join(scenes)
    assert [s.text for s in split_scenes(body, start_line=1)] == scenes


@pytest.mark.req("REQ-FMT-004")
@given(st.lists(scene, min_size=1, max_size=4))
def test_fenced_separators_never_split(lines: list[str]) -> None:
    fenced = "```\n" + "\n---\n".join(lines) + "\n```"
    assert len(split_scenes(fenced, start_line=1)) == 1
