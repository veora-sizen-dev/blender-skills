# Compatibility and security notes

## Agent clients

The MCP server uses stdio JSON-RPC and exposes standard MCP tools. Client setup differs by product and version. Configure the executable and absolute script path in the client's MCP settings.

The repository's existing `.claude-plugin/`, `.claude/skills/`, and `.cursor/` content is retained. The MCP server is an additional portable interface, not a replacement for those native skill formats.

A direct ChatGPT Plugin Store installation is not provided. ChatGPT use requires a supported MCP connection/runtime and its own authorization/configuration process.

## Blender execution

The MCP skill server is read-only. Actual Blender operations require a separate Blender MCP server and Blender add-on. Do not expose Blender's arbitrary-code execution endpoint to untrusted clients or networks.

## Network and credentials

- No outbound network requests are made by this server.
- No API keys are required.
- No telemetry is collected.
- No paid model or asset-generation API is invoked.
- The existing `meshy-3d` skill may describe workflows that require a Meshy API key and paid credits; those are not called by this server.

## Filesystem boundaries

Skill and reference reads are restricted to the repository's skill directory. Path traversal is rejected. No write operations are exposed.
