"""Script stripping (REQ-SEC-004) and CSS value hygiene (REQ-FMT-016)."""

import re

_SCRIPT = re.compile(r"<script\b[^>]*>.*?</script\s*>|<script\b[^>]*/?>", re.IGNORECASE | re.DOTALL)
_EVENT_ATTR = re.compile(r"""\s+on[a-z]+\s*=\s*(?:"[^"]*"|'[^']*'|[^\s>]+)""", re.IGNORECASE)
_JS_URL = re.compile(r"""(\s(?:href|src|xlink:href)\s*=\s*["']?)\s*javascript:[^"'\s>]*""", re.IGNORECASE)
_CSS_FORBIDDEN = re.compile(r"[<>{};\\]|/\*|\*/")


def strip_scripts(html: str) -> tuple[str, int]:
    """Remove script elements, inline event handlers and javascript: URLs; return the count."""
    html, scripts = _SCRIPT.subn("", html)
    html, events = _EVENT_ATTR.subn("", html)
    html, urls = _JS_URL.subn(r"\1#", html)
    return html, scripts + events + urls


def css_value(value: str) -> str:
    """Keep a user-supplied CSS value inside its declaration."""
    return _CSS_FORBIDDEN.sub("", value).strip()
