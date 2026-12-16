# Blender Skills Plugin

Portable MCP companion for the complete Blender Skills library in this repository.

## What is included

- The original 95 skill folders and their references remain in `../.claude/skills/`.
- A dependency-free, read-only MCP server that exposes skill discovery and retrieval.
- Five MCP tools: list, search, read a skill, read a reference, and recommend a skill workflow.
- No network access, no telemetry, no Blender code execution, and no modification of project files by this server.

## Requirements

- Python 3.10+
- An MCP-compatible client
- For actual Blender operations: a separately installed Blender add-on and trusted Blender MCP server.

## Run

From the repository root:

```bash
python plugin/server.py
```

Configure your MCP client to launch the script with stdio transport. Example configuration:

```json
{
  "mcpServers": {
    "blender-skills": {
      "command": "python",
      "args": ["/absolute/path/to/blender-skills/plugin/server.py"]
    }
  }
}
```

Use an absolute path on Windows, macOS, or Linux. Restart the client after saving its MCP configuration. If you install the server as a Python package outside this repository, set `BLENDER_SKILLS_ROOT` to the absolute path of the repository's `.claude/skills` directory.

## Available tools

| Tool | Purpose |
|---|---|
| `list_blender_skills` | List the available specialist skills |
| `search_blender_skills` | Search skill names and descriptions |
| `read_blender_skill` | Retrieve the full SKILL.md |
| `read_blender_reference` | Retrieve a skill's supporting reference |
| `recommend_blender_workflow` | Suggest relevant skill sequence for a task |

## Important execution boundary

This plugin is a skill knowledge and routing server. It does **not** itself create meshes, render frames, animate objects, or execute arbitrary Python inside Blender. Those actions require a separate Blender MCP server/add-on connection. Review the tools and permissions of that server independently.

The repository already contains client-specific Claude Code and Cursor skill mirrors and Blender MCP configuration. Keep those configurations separate; do not assume every MCP client reads the same config file.

## Tests

Run from repository root:

```bash
python -m unittest discover -s plugin/tests -v
```

## License

MIT. Preserve the upstream copyright and license notices in redistributed copies.
