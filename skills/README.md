# framedown agent skills

A skill teaches an AI agent how to make videos with framedown: the Markdown format, the review
loop (validate → plan → check → snapshot → draft render → final render), the limits that keep
videos watchable, narration, captions and languages. Pick the variant for your agent:

| Variant | For | Works through |
| --- | --- | --- |
| [`claude-code/framedown/`](claude-code/framedown/) | Claude Code | the `framedown` command (and the MCP server when connected) |
| [`claude-desktop/framedown/`](claude-desktop/framedown/) · [`framedown.zip`](claude-desktop/framedown.zip) | Claude Desktop and claude.ai | the framedown MCP server's tools only (no shell) |
| [`general/framedown/`](general/framedown/) | any agent that reads `SKILL.md` and can run shell commands | the `framedown` command only |

All three share the same `references/` (format, layouts, motion, voice, review, recipes),
copied from the skill bundled in the Python package.

## Claude Code

```bash
framedown skills install                 # ~/.claude/skills/framedown (the bundled skill)
cp -r skills/claude-code/framedown ~/.claude/skills/framedown        # or this variant, for every project
cp -r skills/claude-code/framedown .claude/skills/framedown          # or for one project only
```

Optional MCP server: `claude mcp add framedown -- framedown mcp --root /path/to/project`.

## Claude Desktop

1. Install framedown with the MCP extra on your machine: `pip install "framedown[mcp]"`, then
   `framedown install`.
2. Add the server to Claude Desktop's `claude_desktop_config.json` (Settings → Developer → Edit config):

   ```json
   {
     "mcpServers": {
       "framedown": {
         "command": "framedown",
         "args": ["mcp", "--root", "/absolute/path/to/your/videos"]
       }
     }
   }
   ```

3. Upload the skill: Settings → Capabilities → Skills → upload
   [`claude-desktop/framedown.zip`](claude-desktop/framedown.zip).
4. Restart Claude Desktop. The framedown tools can only read and write inside `--root`. To let
   Claude save `video.md` files there, also enable a filesystem extension for the same folder.

## Other agents

Copy [`general/framedown/`](general/framedown/) to wherever your agent loads skills from (for
example a `skills/` or `.agents/skills/` folder), or paste its `SKILL.md` into the agent's
instructions. The agent needs a shell to run `framedown` and a way to look at PNG frames.

## Maintainers

`references/` and the zip are generated: edit the bundled skill in
`src/framedown/skills/framedown/`, then run `python tools/build_skills.py`.
`python tools/build_skills.py --check` (also run by the test suite) fails when they are stale.
