#!/usr/bin/env python3
"""Read-only MCP server for the Blender Skills library."""
from __future__ import annotations
import json, os, re, sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
SKILLS_ROOT = Path(os.environ.get("BLENDER_SKILLS_ROOT", str(ROOT / ".claude" / "skills"))).resolve()
PROTOCOL_VERSION = "2024-11-05"

def _safe_file(base: Path, relative: str) -> Path:
    candidate = (base / relative).resolve()
    if candidate != base and base not in candidate.parents:
        raise ValueError("Path escapes the permitted skills directory")
    if not candidate.is_file():
        raise FileNotFoundError(relative)
    return candidate

def _skill_dirs() -> list[Path]:
    if not SKILLS_ROOT.is_dir():
        return []
    return sorted(p for p in SKILLS_ROOT.iterdir() if p.is_dir() and (p / "SKILL.md").is_file())

def _metadata(skill_file: Path) -> dict[str, str]:
    raw = skill_file.read_text(encoding="utf-8")
    name, description = skill_file.parent.name, ""
    match = re.match(r"^---\s*\n(.*?)\n---", raw, re.S)
    if match:
        front = match.group(1)
        n = re.search(r"(?m)^name:\s*(.+)$", front)
        d = re.search(r"(?m)^description:\s*(.+)$", front)
        if n: name = n.group(1).strip().strip("\"'")
        if d: description = d.group(1).strip().strip("\"'")
    if not description:
        description = next((line.strip() for line in raw.splitlines()
                            if line.strip() and not line.startswith(("#", "---"))), "")
    return {"name": name, "description": description[:500]}

def _text_result(value: str) -> dict[str, Any]:
    return {"content": [{"type": "text", "text": value}]}

def _tool_specs() -> list[dict[str, Any]]:
    return [
      {"name":"list_blender_skills","description":"List Blender specialist skills, optionally filtered by keyword.","inputSchema":{"type":"object","properties":{"filter":{"type":"string"}}}},
      {"name":"search_blender_skills","description":"Search skill names and descriptions.","inputSchema":{"type":"object","properties":{"query":{"type":"string"}},"required":["query"]}},
      {"name":"read_blender_skill","description":"Read a complete SKILL.md by skill directory name.","inputSchema":{"type":"object","properties":{"skill":{"type":"string"}},"required":["skill"]}},
      {"name":"read_blender_reference","description":"Read a reference file belonging to a skill.","inputSchema":{"type":"object","properties":{"skill":{"type":"string"},"path":{"type":"string"}},"required":["skill","path"]}},
      {"name":"recommend_blender_workflow","description":"Find relevant skills for a Blender task. Execution requires a separate Blender MCP server.","inputSchema":{"type":"object","properties":{"task":{"type":"string"}},"required":["task"]}}
    ]

def _call_tool(name: str, args: dict[str, Any]) -> dict[str, Any]:
    dirs = _skill_dirs()
    if name == "list_blender_skills":
        filt = str(args.get("filter", "")).lower()
        items = [f"- {p.name}: {_metadata(p / 'SKILL.md')['description']}" for p in dirs
                 if not filt or filt in p.name.lower() or filt in _metadata(p / "SKILL.md")["description"].lower()]
        return _text_result(f"Skills found: {len(items)}\n" + "\n".join(items))
    if name in ("search_blender_skills", "recommend_blender_workflow"):
        query = str(args.get("query" if name == "search_blender_skills" else "task", "")).strip().lower()
        if not query: return _text_result("Provide a non-empty query/task.")
        terms = [x for x in re.findall(r"[a-z0-9_-]+", query) if len(x) > 2]
        ranked = []
        for p in dirs:
            desc = _metadata(p / "SKILL.md")["description"]
            hay = (p.name + " " + desc).lower()
            score = sum((3 if term in p.name.lower() else 1) for term in terms if term in hay)
            if score: ranked.append((score, p.name, desc))
        ranked.sort(reverse=True)
        rows = [f"- {n} (match {s}): {d}" for s,n,d in ranked[:20]]
        if name == "recommend_blender_workflow":
            rows = ["Suggested relevant skills (review and sequence for the task):"] + [f"{i}. {n} — {d}" for i,(_,n,d) in enumerate(ranked[:8],1)]
            rows += ["", "Execution boundary: this server only provides skill knowledge. Connect a separate trusted Blender MCP server to operate Blender."]
        return _text_result("\n".join(rows) or "No matching skills found.")
    if name == "read_blender_skill":
        skill = str(args.get("skill", ""))
        if not re.fullmatch(r"[a-zA-Z0-9_-]+", skill): raise ValueError("Invalid skill identifier")
        return _text_result(_safe_file(SKILLS_ROOT, f"{skill}/SKILL.md").read_text(encoding="utf-8"))
    if name == "read_blender_reference":
        skill, rel = str(args.get("skill", "")), str(args.get("path", ""))
        if not re.fullmatch(r"[a-zA-Z0-9_-]+", skill): raise ValueError("Invalid skill identifier")
        base = (SKILLS_ROOT / skill / "references").resolve()
        if not base.is_dir(): raise FileNotFoundError(f"No references directory for {skill}")
        return _text_result(_safe_file(base, rel).read_text(encoding="utf-8"))
    raise ValueError(f"Unknown tool: {name}")

def _handle(msg: dict[str, Any]) -> dict[str, Any] | None:
    method, req_id = msg.get("method"), msg.get("id")
    params = msg.get("params") or {}
    if method in ("notifications/initialized", "notifications/cancelled"): return None
    if method == "initialize":
        return {"jsonrpc":"2.0","id":req_id,"result":{"protocolVersion":PROTOCOL_VERSION,"capabilities":{"tools":{"listChanged":False}},"serverInfo":{"name":"blender-skills-mcp","version":"1.0.0"}}}
    if method == "ping": return {"jsonrpc":"2.0","id":req_id,"result":{}}
    if method == "tools/list": return {"jsonrpc":"2.0","id":req_id,"result":{"tools":_tool_specs()}}
    if method == "tools/call":
        try: result = _call_tool(str(params.get("name","")), params.get("arguments") or {})
        except Exception as exc: result = {"isError":True,"content":[{"type":"text","text":f"{type(exc).__name__}: {exc}"}]}
        return {"jsonrpc":"2.0","id":req_id,"result":result}
    if req_id is not None: return {"jsonrpc":"2.0","id":req_id,"error":{"code":-32601,"message":f"Method not found: {method}"}}
    return None

def main() -> None:
    for line in sys.stdin:
        try:
            msg = json.loads(line)
            if isinstance(msg, dict):
                response = _handle(msg)
                if response is not None:
                    sys.stdout.write(json.dumps(response, ensure_ascii=False) + "\n")
                    sys.stdout.flush()
        except Exception as exc:
            sys.stdout.write(json.dumps({"jsonrpc":"2.0","id":None,"error":{"code":-32700,"message":str(exc)}}) + "\n")
            sys.stdout.flush()

if __name__ == "__main__":
    main()
