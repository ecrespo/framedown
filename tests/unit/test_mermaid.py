"""T-602 — Mermaid flowchart subset (REQ-FMT-014, API A.5.1)."""

import pytest
from hypothesis import given
from hypothesis import strategies as st

from framedown.mermaid import MermaidError, layout, parse, svg
from framedown.parse.elements import extract_elements

SRC = """graph LR
  A[Write] --> B(Check) -->|ok| C{Render?}
  C -- yes --> D((Done))
  C -.-> A
  %% comment
  E([Alone]); B ==> E
"""


@pytest.mark.req("REQ-FMT-014")
def test_parse_nodes_edges_and_labels() -> None:
    g = parse(SRC)
    assert g.direction == "LR"
    assert [(n.id, n.text, n.shape) for n in g.nodes] == [
        ("A", "Write", "rect"),
        ("B", "Check", "round"),
        ("C", "Render?", "rhombus"),
        ("D", "Done", "circle"),
        ("E", "Alone", "stadium"),
    ]
    assert [(e.source, e.target, e.kind, e.label) for e in g.edges] == [
        ("A", "B", "arrow", ""),
        ("B", "C", "arrow", "ok"),
        ("C", "D", "arrow", "yes"),
        ("C", "A", "dotted", ""),
        ("B", "E", "thick", ""),
    ]


@pytest.mark.req("REQ-FMT-014")
@pytest.mark.parametrize("direction", ["TD", "TB", "LR", "RL", "BT"])
def test_all_directions(direction: str) -> None:
    assert parse(f"flowchart {direction}\nA --> B").direction == direction


@pytest.mark.req("REQ-FMT-014")
@pytest.mark.parametrize(
    ("src", "line"),
    [
        ("sequenceDiagram\nA->>B: hi", 1),
        ('pie\n"a": 1', 1),
        ("graph XY\nA-->B", 1),
        ("graph TD\nA --> B\nsubgraph one\nC\nend", 3),
        ("graph TD\nA --> B\nclassDef red fill:#f00", 3),
        ("graph TD\nA --> B\nstyle A fill:#f00", 3),
        ("graph TD\nA --> B\nclick A call()", 3),
        ("graph TD\nA -> B", 2),
    ],
)
def test_unsupported_fails_with_line(src: str, line: int) -> None:
    with pytest.raises(MermaidError) as info:
        parse(src)
    assert info.value.line == line


@pytest.mark.req("REQ-FMT-014")
def test_fence_reports_e008_with_file_line() -> None:
    result = extract_elements(
        "# A\n\n```mermaid\ngraph TD\nA --> B\nsubgraph x\n```\n", scene_id="s1", first_line=5, file="v.md"
    )
    [diag] = result.diagnostics
    assert (diag.code, diag.line) == ("FD-E008", 10)
    assert result.elements[1].kind == "mermaid"


def test_layout_ranks_follow_edges_and_ignore_back_edges() -> None:
    placed = layout(parse(SRC))
    rank = {n.id: n.rank for n in placed.nodes}
    assert rank["A"] < rank["B"] < rank["C"] < rank["D"]
    assert rank["E"] > rank["B"]
    xs = [n.x for n in sorted(placed.nodes, key=lambda n: n.rank)]
    assert xs == sorted(xs)  # LR: ranks go left to right
    td = layout(parse("graph TD\nA --> B"))
    assert td.nodes[0].y < td.nodes[1].y
    bt = layout(parse("graph BT\nA --> B"))
    assert bt.nodes[0].y > bt.nodes[1].y


def test_svg_escapes_labels_and_marks_nodes() -> None:
    out = svg(parse('graph TD\nA["<script>x</script>"] --> B[b & c]'), element_id="s1-e2")
    assert "<script>" not in out
    assert "&lt;script&gt;" in out
    assert "b &amp; c" in out
    assert out.count('data-fd-node="s1-e2-n') == 2
    assert out.count('data-fd-edge="s1-e2-') == 1
    assert 'pathLength="1"' in out


@given(st.lists(st.tuples(st.integers(0, 7), st.integers(0, 7)), min_size=1, max_size=20))
def test_any_small_graph_lays_out(edges: list[tuple[int, int]]) -> None:
    src = "graph TD\n" + "\n".join(f"N{a} --> N{b}" for a, b in edges)
    placed = layout(parse(src))
    assert all(n.width > 0 and n.height > 0 for n in placed.nodes)
    assert placed.width > 0
    assert placed.height > 0


@pytest.mark.req("REQ-SEC-001")
def test_size_limits() -> None:
    many = "graph TD\n" + "\n".join(f"N{i} --> N{i + 1}" for i in range(150))
    with pytest.raises(MermaidError, match="nodes"):
        parse(many)
    with pytest.raises(MermaidError, match="characters"):
        parse("graph TD\nA[" + "x" * 20_000 + "]")


@pytest.mark.req("REQ-SEC-004")
def test_element_id_is_escaped_in_svg() -> None:
    out = svg(parse("graph TD\nA --> B"), element_id="x'<b>")
    assert "<b>" not in out
    assert "&lt;b&gt;" in out
