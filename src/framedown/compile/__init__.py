"""HTML compilation (technical design §3.4)."""

from framedown.compile.html import (
    CompileResult,
    caption_band,
    compile_html,
    data_url,
    scene_has_narration,
    write_build,
)

__all__ = ["CompileResult", "caption_band", "compile_html", "data_url", "scene_has_narration", "write_build"]
