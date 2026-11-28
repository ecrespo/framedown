"""Element attributes `{key=value .class #id flag}` (REQ-FMT-008)."""

import re
from dataclasses import dataclass, field

_TRAILING = re.compile(r"\s*\{([^{}]*)\}\s*$")
_TOKEN = re.compile(
    r"""\s*(?:
        \.(?P<cls>[A-Za-z_][\w-]*)
      | \#(?P<id>[A-Za-z_][\w-]*)
      | (?P<key>[A-Za-z_][\w-]*)=(?:"(?P<dq>[^"]*)"|'(?P<sq>[^']*)'|(?P<bare>[^\s"',]+))
      | (?P<flag>[A-Za-z_][\w-]*)
    )(?=\s|$)""",
    re.VERBOSE,
)


@dataclass
class Attrs:
    values: dict[str, str] = field(default_factory=dict)
    classes: list[str] = field(default_factory=list)
    id: str | None = None


def parse_attr_tokens(content: str) -> Attrs | None:
    """Parse the inside of `{…}`; None if any token is not a valid attribute token."""
    if not content.strip():
        return None
    attrs = Attrs()
    pos = 0
    while pos < len(content):
        if not content[pos:].strip():
            break
        match = _TOKEN.match(content, pos)
        if not match:
            return None
        if match["cls"]:
            attrs.classes.append(match["cls"])
        elif match["id"]:
            attrs.id = match["id"]
        elif match["key"]:
            value = next(v for v in (match["dq"], match["sq"], match["bare"]) if v is not None)
            if match["key"] == "id":
                attrs.id = value
            elif match["key"] == "class":
                attrs.classes.extend(value.split())
            else:
                attrs.values[match["key"]] = value
        else:
            attrs.values[match["flag"]] = "true"
        pos = match.end()
    return attrs


def split_trailing_attrs(text: str) -> tuple[str, Attrs | None]:
    match = _TRAILING.search(text)
    if not match:
        return text, None
    attrs = parse_attr_tokens(match[1])
    if attrs is None:
        return text, None
    return text[: match.start()].rstrip(), attrs
