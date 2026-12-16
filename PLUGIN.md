# Blender Skills Plugin — Project Entry Point

This repository contains the complete Blender Skills library plus a portable MCP discovery plugin.

## Preserved source library

- 95 unique skill directories in `.claude/skills/`
- 95 synchronized Cursor skill files in `.cursor/skills/`
- 175 shared reference files in the Claude skills tree
- Existing Claude Code plugin metadata and Blender MCP client configurations

## Plugin implementation

See [plugin/README.md](plugin/README.md), [plugin/manifest.json](plugin/manifest.json), and [plugin/server.py](plugin/server.py).

The plugin exposes skill discovery and full-text skill/reference retrieval through MCP. Blender execution remains delegated to the separately configured Blender MCP server.

## Run and test

```bash
python plugin/server.py
python -m unittest discover -s plugin/tests -v
```

## Source preservation

The conversion is additive. It does not rewrite, remove, rename, or flatten the existing skill folders, reference files, website, or native client configurations.
