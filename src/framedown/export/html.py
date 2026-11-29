"""Standalone HTML player export (REQ-EXP-002)."""

from importlib.resources import files
from pathlib import Path

PLAYER_CSS = """
html, body { width: auto; height: auto; min-height: 100vh; overflow: hidden; background: #0d0d10; }
body { display: flex; flex-direction: column; align-items: center; justify-content: center; }
.fd-player-frame { position: relative; overflow: hidden; }
.fd-player-frame > .fd-stage { transform-origin: 0 0; position: absolute; left: 0; top: 0; }
.fd-controls { display: flex; gap: 12px; align-items: center; width: min(100vw, 960px); height: 56px;
  padding: 0 12px; box-sizing: border-box; color: #ddd; font: 14px system-ui, sans-serif; }
.fd-controls button { min-width: 72px; padding: 6px 10px; border-radius: 6px; border: 1px solid #555;
  background: #222; color: #eee; cursor: pointer; font: inherit; }
.fd-controls input[type=range] { flex: 1; }
.fd-controls [data-fd-time] { font-variant-numeric: tabular-nums; }
"""

CONTROLS = (
    '<div class="fd-controls"><button type="button" data-fd-play>Play</button>'
    '<input type="range" min="0" value="0" data-fd-scrub aria-label="Time">'
    '<span data-fd-time aria-live="off"></span></div>'
)


def player_source() -> str:
    return (files("framedown.export") / "player.js").read_text(encoding="utf-8")


def player_html(page: str) -> str:
    """Wrap a compiled page with player controls."""
    page = page.replace("</head>", f'<style id="fd-player">{PLAYER_CSS}</style>\n</head>', 1)
    page = page.replace('<div class="fd-stage">', '<div class="fd-player-frame"><div class="fd-stage">', 1)
    page = page.replace(
        '<script type="application/json" id="fd-timeline">',
        f'</div>\n{CONTROLS}\n<script type="application/json" id="fd-timeline">',
        1,
    )
    return page.replace("</body>", f"<script>\n{player_source()}</script>\n</body>", 1)


def write_player(page: str, out_dir: Path) -> Path:
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / "index.html"
    path.write_text(player_html(page), encoding="utf-8")
    return path
