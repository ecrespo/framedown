"""T-105 — block → element extraction (REQ-PARSE-002, REQ-FMT-008/009/010/015/019)."""

import pytest

from framedown.parse.elements import extract_elements, infer_layout


def _extract(text: str, first_line: int = 1):  # type: ignore[no-untyped-def]
    return extract_elements(text, scene_id="s1", first_line=first_line, file="v.md")


@pytest.mark.req("REQ-FMT-019")
def test_roles_kicker_headline_body() -> None:
    result = _extract("## Demo · framedown\n# Markdown → vídeo\nEscribes escenas.\n## Later\n")
    kinds = [(e.kind, e.role, e.text) for e in result.elements]
    assert kinds == [
        ("heading", "kicker", "Demo · framedown"),
        ("heading", "headline", "Markdown → vídeo"),
        ("paragraph", "body", "Escribes escenas."),
        ("heading", "body", "Later"),
    ]
    assert [e.id for e in result.elements] == ["s1-e1", "s1-e2", "s1-e3", "s1-e4"]


@pytest.mark.req("REQ-PARSE-002")
def test_source_lines_are_file_relative() -> None:
    result = _extract("# A\n\ntext\n\n- one\n- two\n", first_line=20)
    assert [(e.kind, e.line) for e in result.elements] == [("heading", 20), ("paragraph", 22), ("list", 24)]
    assert [i.text for i in result.elements[2].items] == ["one", "two"]
    assert [i.id for i in result.elements[2].items] == ["s1-e3-i1", "s1-e3-i2"]


@pytest.mark.req("REQ-PARSE-002")
def test_inline_markdown_kept_as_html() -> None:
    [el] = _extract("# Una escena por `---`").elements
    assert el.text == "Una escena por ---"
    assert el.html == "Una escena por <code>---</code>"


@pytest.mark.req("REQ-PARSE-002")
def test_code_and_table() -> None:
    result = _extract(
        '```python {steps="1-2"}\nprint(1)\nprint(2)\n```\n\n| Escena | Segundos |\n|---|---|\n| A | 4 |\n| B | 5 |\n'
    )
    code, table = result.elements
    assert code.kind == "code"
    assert code.code is not None
    assert (code.code.lang, code.code.source) == ("python", "print(1)\nprint(2)\n")
    assert code.attrs == {}
    assert code.code.steps == [(1, 2)]  # Phase 6: parsed into steps (REQ-FMT-013)
    assert table.kind == "table"
    assert table.table is not None
    assert table.table.header == ["Escena", "Segundos"]
    assert table.table.rows == [["A", "4"], ["B", "5"]]
    assert table.table.row_lines == [8, 9]


@pytest.mark.req("REQ-FMT-008")
def test_element_attributes_on_heading_paragraph_and_items() -> None:
    result = _extract("# Title {enter=blur at=1.2 #intro .big}\n\nBody {enter=zoom}\n\n- item {at=2}\n")
    heading, para, lst = result.elements
    assert (heading.id, heading.text, heading.enter, heading.at, heading.classes) == (
        "intro",
        "Title",
        "blur",
        1.2,
        ["big"],
    )
    assert para.enter == "zoom"
    assert lst.items[0].at == 2.0
    assert lst.items[0].text == "item"


@pytest.mark.req("REQ-FMT-008")
def test_invalid_element_attribute_values() -> None:
    result = _extract("# T {enter=bounce at=soon}\n")
    assert sorted(d.code for d in result.diagnostics) == ["FD-E005", "FD-E013"]


@pytest.mark.req("REQ-FMT-010")
def test_image_element_with_attributes() -> None:
    [img] = _extract("![A photo](assets/photo.jpg){kenburns fit=cover}\n").elements
    assert (img.kind, img.src, img.alt) == ("image", "assets/photo.jpg", "A photo")
    assert img.attrs == {"kenburns": "true", "fit": "cover"}


def test_video_element_kind() -> None:
    [vid] = _extract("![](clip.mp4){start=2 duration=4 muted}\n").elements
    assert vid.kind == "video"
    assert vid.attrs == {"start": "2", "duration": "4", "muted": "true"}


@pytest.mark.req("REQ-FMT-015")
def test_raw_html_and_style_pass_through() -> None:
    result = _extract('<div class="x">hi</div>\n\n<style>\n.x { color: red }\n</style>\n')
    assert [e.kind for e in result.elements] == ["html", "html"]
    assert '<div class="x">hi</div>' in result.elements[0].html
    assert ".x { color: red }" in result.elements[1].html


def test_html_comments_are_ignored() -> None:
    assert _extract("<!-- note -->\n# A\n").elements[0].kind == "heading"


@pytest.mark.req("REQ-FMT-009")
def test_narration_alerts_extracted_not_rendered() -> None:
    result = _extract("# A\n\n> [!SAY]\n> Hola a todos.\n\n> [!SAY:en]\n> Hello everyone.\n\n> A quote\n")
    assert [e.kind for e in result.elements] == ["heading", "paragraph"]
    assert result.elements[1].role == "quote"
    assert {(n.lang, n.text) for n in result.narration} == {
        (None, "Hola a todos."),
        ("en", "Hello everyone."),
    }


def test_mermaid_fence_kind() -> None:
    [el] = _extract("```mermaid\ngraph LR\nA-->B\n```\n").elements
    assert el.kind == "mermaid"


@pytest.mark.parametrize(
    ("text", "layout"),
    [
        ("# A\ntext", "title"),
        ("# A\n- x", "list"),
        ("```py\nx\n```", "code"),
        ("| a | 1 |\n|---|---|\n| b | 2 |", "bars"),
        ("![](x.png)", "media"),
    ],
)
def test_layout_inference(text: str, layout: str) -> None:
    assert infer_layout(_extract(text).elements) == layout
