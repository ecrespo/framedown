# Recipe: 20-second launch clip (vertical)

```markdown
---
framedown: 1
title: Launch
size: 9:16
fps: 30
transition: zoom 0.5
duration: 3
style:
  accent: "#ffb347"
---

<!-- layout: title, enter: zoom -->
## New
# framedown 0.2

---

<!-- layout: list, duration: 4 -->
# Now with
- MCP server
- HyperFrames export
- Overflow checks

---

<!-- layout: title, transition: cut -->
# Try it today
```

Vertical videos need shorter lines: ≤ 4 words per headline. Export for editing with
`framedown export video.md --format hyperframes` or `export(path=..., format="hyperframes")`.
