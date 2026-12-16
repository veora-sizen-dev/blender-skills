#!/usr/bin/env python3
"""Read-only MCP server for the Blender Skills library.

This server exposes skill discovery and reference retrieval. It does not execute
Blender Python, launch Blender, call paid APIs, or modify project files.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
SKILLS_ROOT = (ROOT / ".claude" / "skills").resolve()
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
    name = skill_file.parent.name
    description = ""
    match = re.match(r"^---\\s*\\n(.*?)\\n---", raw, re.S)
    if match:
        front = match.group(1)
        n = re.search(r"(?m)^name:\\s*(.+)$", front)
        d = re.search(r"(?m)^description:\\s*(.+)$", front)
        if n:
            name = n.group(1).strip().strip('"\\'')
        if d:
            description = d.group(1).strip().strip('"\\'')
    if not description:
        for line in raw.splitlines():
            if line.strip() and not line.startswith("#") and not line.startswith("---"):
                description = line.strip()
                break
    return {"name": name, "description": description[:500]}


def _text_result(text: str) -> dict[str, Any]:
    return {"content": [{"type": "text", "text": text}]}


def _tool_specs() -> list[dict[str, Any]]:
    return [
        {"name":"list_blender_skills","description":"List all installed Blender specialist skills, optionally filtered by a category keyword.","inputSchema":{"type":"object","properties":{"filter":{"type":"string","description":"Optional substring to match skill name or description."}}}},
        {"name":"search_blender_skills","description":"Search skill names and descriptions and return likely matches.","inputSchema":{"type":"object","properties":{"query":{"type":"string"}},"required":["query"]}},
        {"name":"read_blender_skill","description":"Read the complete SKILL.md for one skill by directory name.","inputSchema":{"type":"object","properties":{"skill":{"type":"string"}},"required":["skill"]}},
        {"name":"read_blender_reference","description":"Read a reference file belonging to a skill. Provide a skill directory and a relative reference path.","inputSchema":{"type":"object","properties":{"skill":{"type":"string"},"path":{"type":"string"}},"required":["skill","path"]}},
        {"name":"recommend_blender_workflow","description":"Find relevant skills for a Blender production task and return their descriptions and suggested sequence. This is guidance only; execution requires a connected Blender MCP server.","inputSchema":{"type":"object","properties":{"task":{"type":"string"}},"required":["task"]}}
    ]


def _call_tool(name: str, args: dict[str, Any]) -> dict[str, Any]:
    dirs = _skill_dirs()
    if name == "list_blender_skills":
        filt = str(args.get("filter", "")).lower()
        items = []
        for folder in dirs:
            meta = _metadata(folder / "SKILL.md")
            if not filt or filt in folder.name.lower() or filt in meta["description"].lower():
                items.append(f"- {folder.name}: {meta['description']}")
        return _text_result(f"Skills found: {len(items)}\\n" + "\\n".join(items))
    if name == "search_blender_skills":
        query = str(args.get("query", "")).strip().lower()
        if not query:
            return _text_result("Provide a non-empty query.")
        terms = [x for x in re.findall(r"[a-z0-9_-]+", query) if len(x) > 2]
        scored = []
        for folder in dirs:
            meta = _metadata(folder / "SKILL.md")
            hay = (folder.name + " " + meta["description"]).lower()
            score = sum(3 if term in folder.name.lower() else 1 for term in terms if term in hay)
            if score:
                scored.append((score, folder.name, meta["description"]))
        scored.sort(reverse=True)
        return _text_result("\\n".join(f"- {n} (match {s}): {d}" for s,n,d in scored[:20]) or "No matching skills found.")
    if name == "read_blender_skill":
        skill = str(args.get("skill", ""))
        if not re.fullmatch(r"[a-zA-Z0-9_-]+", skill):
            raise ValueError("Invalid skill identifier")
        path = _safe_file(SKILLS_ROOT, f"{skill}/SKILL.md")
        return _text_result(path.read_text(encoding="utf-8"))
    if name == "read_blender_reference":
        skill = str(args.get("skill", ""))
        rel = str(args.get("path", ""))
        if not re.fullmatch(r"[a-zA-Z0-9_-]+", skill):
            raise ValueError("Invalid skill identifier")
        base = (SKILLS_ROOT / skill / "references").resolve()
        if not base.is_dir():
            raise FileNotFoundError(f"No references directory for {skill}")
        path = _safe_file(base, rel)
        return _text_result(path.read_text(encoding="utf-8"))
    if name == "recommend_blender_workflow":
        task = str(args.get("task", "")).strip()
        if not task:
            return _text_result("Provide a production task.")
        terms = [x for x in re.findall(r"[a-z0-9_-]+", task.lower()) if len(x) > 2]
        ranked = []
        for folder in dirs:
            meta = _metadata(folder / "SKILL.md")
            hay = (folder.name + " " + meta["description"]).lower()
            score = sum(1 for term in terms if term in hay)
            if score:
                ranked.append((score, folder.name, meta["description"]))
        ranked.sort(reverse=True)
        chosen = ranked[:8]
        body = ["Suggested skill sequence (review and adapt to the task):"]
        body += [f"{i}. {n} — {d}" for i,(_,n,d) in enumerate(chosen,1)]
        body += ["", "Execution note: this MCP server only provides skill knowledge. To operate Blender, connect a separate trusted Blender MCP server and review any write-capable action before execution."]
        return _text_result("\\n".join(body))
    raise ValueError(f"Unknown tool: {name}")


def _handle(msg: dict[str, Any]) -> dict[str, Any] | None:
    method = msg.get("method")
    req_id = msg.get("id")
    params = msg.get("params") or {}
    if method == "notifications/initialized" or method == "notifications/cancelled":
        return None
    if method == "initialize":
        return {"jsonrpc":"2.0","id":req_id,"result":{
            "protocolVersion":PROTOCOL_VERSION,
            "capabilities":{"tools":{"listChanged":False}},
            "serverInfo":{"name":"blender-skills-mcp","version":"1.0.0"}
        }}
    if method == "ping":
        return {"jsonrpc":"2.0","id":req_id,"result":{}}
    if method == "tools/list":
        return {"jsonrpc":"2.0","id":req_id,"result":{"tools":_tool_specs()}}
    if method == "tools/call":
        try:
            result = _call_tool(str(params.get("name","")), params.get("arguments") or {})
            return {"jsonrpc":"2.0","id":req_id,"result":result}
        except Exception as exc:
            return {"jsonrpc":"2.0","id":req_id,"result":{"isError":True,"content":[{"type":"text","text":f"{type(exc).__name__}: {exc}"}]}}
    if req_id is not None:
        return {"jsonrpc":"2.0","id":req_id,"error":{"code":-32601,"message":f"Method not found: {method}"}}
    return None


def main() -> None:
    for line in sys.stdin:
        try:
            msg = json.loads(line)
            if not isinstance(msg, dict):
                continue
            response = _handle(msg)
            if response is not None:
                sys.stdout.write(json.dumps(response, ensure_ascii=False) + "\\n")
                sys.stdout.flush()
        except Exception as exc:
            sys.stdout.write(json.dumps({"jsonrpc":"2.0","id":None,"error":{"code":-32700,"message":str(exc)}}) + "\\n")
            sys.stdout.flush()


if __name__ == "__main__":
    main()
