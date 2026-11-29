"""Mermaid flowchart subset: parser, layered layout and SVG (REQ-FMT-014, ADR-008, API A.5.1).

framedown draws flowcharts itself instead of bundling mermaid.js: the runtime stays small and
each node gets its own enter animation. Anything outside the subset raises ``MermaidError``
(``FD-E008``) with the 1-based line of the offending statement.
"""

import re
from dataclasses import dataclass, field
from html import escape
from typing import Literal

Direction = Literal["TD", "TB", "LR", "RL", "BT"]
Shape = Literal["rect", "round", "rhombus", "circle", "stadium"]
EdgeKind = Literal["arrow", "line", "dotted", "thick"]

FONT = 28.0
PAD = 24.0
RANK_GAP = 120.0
NODE_GAP = 44.0
MARGIN = 16.0
MAX_NODES = 100
MAX_CHARS = 10_000
UNSUPPORTED = {"subgraph", "end", "classdef", "class", "style", "linkstyle", "click", "direction"}

_HEADER = re.compile(r"^(graph|flowchart)(?:\s+(\S+))?\s*;?\s*$", re.I)
_ID = re.compile(r"[A-Za-z0-9_]+")
_SHAPES: list[tuple[str, str, Shape]] = [
    ("((", "))", "circle"),
    ("([", "])", "stadium"),
    ("[", "]", "rect"),
    ("(", ")", "round"),
    ("{", "}", "rhombus"),
]
_EDGE = re.compile(
    r"""\s*(?:
        (?P<op>-->|---|-\.->|==>)\s*(?:\|(?P<l1>[^|]*)\|)?
      | --\s*(?P<l2>[^->|][^|]*?)\s*-->
      | -\.\s*(?P<l3>[^.|][^|]*?)\s*\.->
      | ==\s*(?P<l4>[^=|][^|]*?)\s*==>
    )\s*""",
    re.X,
)
_KINDS: dict[str, EdgeKind] = {"-->": "arrow", "---": "line", "-.->": "dotted", "==>": "thick"}


class MermaidError(ValueError):
    def __init__(self, message: str, line: int) -> None:
        super().__init__(message)
        self.line = line


@dataclass
class Node:
    id: str
    text: str
    shape: Shape = "rect"


@dataclass(frozen=True)
class Edge:
    source: str
    target: str
    kind: EdgeKind
    label: str = ""


@dataclass
class Graph:
    direction: Direction
    nodes: list[Node] = field(default_factory=list)
    edges: list[Edge] = field(default_factory=list)


# -- parsing -------------------------------------------------------------------------------


def _statements(line: str) -> list[str]:
    """Split on ``;`` outside brackets and quotes."""
    out: list[str] = []
    depth, quote = 0, False
    current: list[str] = []
    for char in line:
        if char == '"':
            quote = not quote
        elif not quote and char in "([{":
            depth += 1
        elif not quote and char in ")]}":
            depth = max(0, depth - 1)
        if char == ";" and depth == 0 and not quote:
            out.append("".join(current))
            current = []
        else:
            current.append(char)
    out.append("".join(current))
    return [s.strip() for s in out if s.strip()]


def _text(raw: str) -> str:
    raw = raw.strip()
    if len(raw) >= 2 and raw[0] == raw[-1] == '"':
        raw = raw[1:-1]
    return raw.strip()


class _Parser:
    def __init__(self, direction: Direction) -> None:
        self.graph = Graph(direction)
        self.index: dict[str, Node] = {}

    def node(self, node_id: str, text: str | None, shape: Shape) -> None:
        known = self.index.get(node_id)
        if known is None:
            known = Node(node_id, node_id)
            self.index[node_id] = known
            self.graph.nodes.append(known)
        if text is not None:
            known.text, known.shape = text, shape

    def node_ref(self, statement: str, pos: int, line: int) -> tuple[str, int]:
        match = _ID.match(statement, pos)
        if match is None:
            raise MermaidError(f"expected a node id at {statement[pos:]!r}", line)
        node_id, pos = match.group(), match.end()
        for opener, closer, shape in _SHAPES:
            if statement.startswith(opener, pos):
                end = statement.find(closer, pos + len(opener))
                if end < 0:
                    raise MermaidError(f"unclosed {opener!r} in {statement!r}", line)
                self.node(node_id, _text(statement[pos + len(opener) : end]), shape)
                return node_id, end + len(closer)
        self.node(node_id, None, "rect")
        return node_id, pos

    def statement(self, statement: str, line: int) -> None:
        keyword = statement.split(maxsplit=1)[0].lower()
        if keyword in UNSUPPORTED:
            raise MermaidError(f"unsupported Mermaid statement {keyword!r}", line)
        source, pos = self.node_ref(statement, 0, line)
        while pos < len(statement):
            match = _EDGE.match(statement, pos)
            if match is None or match.end() == pos:
                raise MermaidError(f"unsupported Mermaid link at {statement[pos:].strip()!r}", line)
            if match["op"]:
                kind, label = _KINDS[match["op"]], match["l1"] or ""
            elif match["l2"]:
                kind, label = "arrow", match["l2"]
            elif match["l3"]:
                kind, label = "dotted", match["l3"]
            else:
                kind, label = "thick", match["l4"] or ""
            target, pos = self.node_ref(statement, match.end(), line)
            self.graph.edges.append(Edge(source, target, kind, _text(label)))
            source = target
            while pos < len(statement) and statement[pos].isspace():
                pos += 1


def parse(source: str) -> Graph:
    if len(source) > MAX_CHARS:
        raise MermaidError(f"Mermaid diagrams are limited to {MAX_CHARS} characters", 1)
    lines = [raw.split("%%", 1)[0] for raw in source.splitlines()]
    numbered = [(n, text.strip()) for n, text in enumerate(lines, start=1) if text.strip()]
    if not numbered:
        raise MermaidError("empty Mermaid diagram", 1)
    first_line, header = numbered[0]
    match = _HEADER.match(header)
    if match is None:
        kind = header.split(maxsplit=1)[0]
        raise MermaidError(f"unsupported Mermaid diagram {kind!r}; only graph/flowchart", first_line)
    direction = (match[2] or "TD").upper()
    if direction not in {"TD", "TB", "LR", "RL", "BT"}:
        raise MermaidError(f"unsupported flowchart direction {match[2]!r}", first_line)
    parser = _Parser(direction)  # type: ignore[arg-type]
    for number, text in numbered[1:]:
        for statement in _statements(text):
            parser.statement(statement, number)
            if len(parser.graph.nodes) > MAX_NODES:
                raise MermaidError(f"Mermaid diagrams are limited to {MAX_NODES} nodes", number)
    return parser.graph


# -- layout --------------------------------------------------------------------------------


@dataclass
class Placed:
    id: str
    text: str
    shape: Shape
    rank: int
    x: float  # center
    y: float
    width: float
    height: float


@dataclass
class Layout:
    nodes: list[Placed]
    edges: list[Edge]
    width: float
    height: float
    direction: Direction


def _size(node: Node) -> tuple[float, float]:
    width = max(len(node.text) * FONT * 0.58 + 2 * PAD, FONT * 3)
    height = FONT * 2.2
    if node.shape == "circle":
        side = max(width, height)
        return side, side
    if node.shape == "rhombus":
        return width * 1.35, height * 1.6
    return width, height


def _ranks(graph: Graph) -> dict[str, int]:
    succ: dict[str, list[str]] = {n.id: [] for n in graph.nodes}
    for edge in graph.edges:
        if edge.source != edge.target:
            succ[edge.source].append(edge.target)
    state: dict[str, int] = {}  # 1 on stack, 2 done
    order: list[str] = []
    forward: dict[str, list[str]] = {n: [] for n in succ}
    for root in succ:
        if root in state:
            continue
        stack: list[tuple[str, int]] = [(root, 0)]
        state[root] = 1
        while stack:
            node, i = stack.pop()
            if i < len(succ[node]):
                stack.append((node, i + 1))
                child = succ[node][i]
                if state.get(child) == 1:
                    continue  # back edge: dropped for ranking
                forward[node].append(child)
                if child not in state:
                    state[child] = 1
                    stack.append((child, 0))
            else:
                state[node] = 2
                order.append(node)
    rank = dict.fromkeys(succ, 0)
    for node in reversed(order):  # reverse post-order is a topological order of the forward DAG
        for child in forward[node]:
            rank[child] = max(rank[child], rank[node] + 1)
    return rank


def layout(graph: Graph) -> Layout:
    rank = _ranks(graph)
    sizes = {n.id: _size(n) for n in graph.nodes}
    layers: dict[int, list[str]] = {}
    for node in graph.nodes:
        layers.setdefault(rank[node.id], []).append(node.id)
    preds: dict[str, list[str]] = {n.id: [] for n in graph.nodes}
    for edge in graph.edges:
        if rank[edge.source] < rank[edge.target]:
            preds[edge.target].append(edge.source)
    position: dict[str, float] = {}
    for r in sorted(layers):
        layer = layers[r]
        if r > 0:
            original = {n: i for i, n in enumerate(layer)}

            def key(n: str, original: dict[str, int] = original) -> tuple[float, int]:
                ps = [position[p] for p in preds[n] if p in position]
                return (sum(ps) / len(ps) if ps else float(original[n]), original[n])

            layer.sort(key=key)
        for i, n in enumerate(layer):
            position[n] = float(i)
    vertical = graph.direction in {"TD", "TB", "BT"}

    def main(n: str) -> float:
        return sizes[n][1] if vertical else sizes[n][0]

    def cross(n: str) -> float:
        return sizes[n][0] if vertical else sizes[n][1]

    thickness = {r: max(main(n) for n in layer) for r, layer in layers.items()}
    spans = {r: sum(cross(n) for n in layer) + NODE_GAP * (len(layer) - 1) for r, layer in layers.items()}
    widest = max(spans.values())
    total_main = sum(thickness.values()) + RANK_GAP * (len(layers) - 1)
    centers: dict[str, tuple[float, float]] = {}
    offset = 0.0
    for r in sorted(layers):
        mid_main = offset + thickness[r] / 2
        if graph.direction in {"BT", "RL"}:
            mid_main = total_main - mid_main
        c = (widest - spans[r]) / 2
        for n in layers[r]:
            mid_cross = c + cross(n) / 2
            c += cross(n) + NODE_GAP
            centers[n] = (mid_cross, mid_main) if vertical else (mid_main, mid_cross)
        offset += thickness[r] + RANK_GAP
    placed = [
        Placed(
            n.id,
            n.text,
            n.shape,
            rank[n.id],
            centers[n.id][0] + MARGIN,
            centers[n.id][1] + MARGIN,
            *sizes[n.id],
        )
        for n in graph.nodes
    ]
    width, height = (widest, total_main) if vertical else (total_main, widest)
    return Layout(placed, list(graph.edges), width + 2 * MARGIN, height + 2 * MARGIN, graph.direction)


# -- SVG -----------------------------------------------------------------------------------


def _border(node: Placed, toward: tuple[float, float]) -> tuple[float, float]:
    """Point where the segment from the node center toward ``toward`` leaves its box."""
    dx, dy = toward[0] - node.x, toward[1] - node.y
    if dx == dy == 0:
        return node.x, node.y
    hw, hh = node.width / 2, node.height / 2
    if node.shape == "circle":
        scale = hw / (dx * dx + dy * dy) ** 0.5
    elif node.shape == "rhombus":
        scale = 1 / (abs(dx) / hw + abs(dy) / hh)
    else:
        scale = min(hw / abs(dx) if dx else float("inf"), hh / abs(dy) if dy else float("inf"))
    return node.x + dx * scale, node.y + dy * scale


def _shape(node: Placed) -> str:
    x, y, w, h = node.x - node.width / 2, node.y - node.height / 2, node.width, node.height
    if node.shape == "circle":
        return f'<ellipse cx="{node.x:.1f}" cy="{node.y:.1f}" rx="{w / 2:.1f}" ry="{h / 2:.1f}"/>'
    if node.shape == "rhombus":
        points = (
            f"{node.x:.1f},{y:.1f} {x + w:.1f},{node.y:.1f} {node.x:.1f},{y + h:.1f} {x:.1f},{node.y:.1f}"
        )
        return f'<polygon points="{points}"/>'
    radius = {"rect": 8.0, "round": 22.0, "stadium": h / 2}[node.shape]
    return f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{radius:.1f}"/>'


def svg(graph: Graph, *, element_id: str) -> str:
    element_id = escape(element_id, quote=True)  # user ids may hold <, > or '
    placed = layout(graph)
    by_id = {n.id: n for n in placed.nodes}
    number = {n.id: i for i, n in enumerate(placed.nodes, start=1)}
    marker = f"{element_id}-arrow"
    parts = [
        f'<svg class="fd-mermaid-svg" viewBox="0 0 {placed.width:.0f} {placed.height:.0f}" '
        f'preserveAspectRatio="xMidYMid meet" role="img" xmlns="http://www.w3.org/2000/svg">',
        f'<defs><marker id="{marker}" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" '
        'markerHeight="7" orient="auto-start-reverse"><path d="M0,0 L10,5 L0,10 z" fill="var(--fd-accent)"/>'
        "</marker></defs>",
    ]
    for k, edge in enumerate(placed.edges, start=1):
        a, b = by_id[edge.source], by_id[edge.target]
        if a is b:
            continue
        x1, y1 = _border(a, (b.x, b.y))
        x2, y2 = _border(b, (a.x, a.y))
        end = "" if edge.kind == "line" else f' marker-end="url(#{marker})"'
        parts.append(
            f'<path class="fd-edge fd-edge-{edge.kind}" data-fd-edge="{element_id}-l{k}" '
            f'data-fd-from="{number[edge.source]}" d="M{x1:.1f},{y1:.1f} L{x2:.1f},{y2:.1f}" '
            f'pathLength="1"{end}/>'
        )
        if edge.label:
            parts.append(
                f'<text class="fd-edge-label" data-fd-edge-label="{element_id}-l{k}" '
                f'x="{(x1 + x2) / 2:.1f}" y="{(y1 + y2) / 2:.1f}">{escape(edge.label)}</text>'
            )
    for node in placed.nodes:
        parts.append(
            f'<g class="fd-node fd-node-{node.shape}" data-fd-node="{element_id}-n{number[node.id]}" '
            f'data-fd-rank="{node.rank}">{_shape(node)}'
            f'<text x="{node.x:.1f}" y="{node.y:.1f}">{escape(node.text)}</text></g>'
        )
    parts.append("</svg>")
    return "".join(parts)
