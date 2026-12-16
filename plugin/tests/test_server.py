import importlib.util
from pathlib import Path

SERVER = Path(__file__).resolve().parents[1] / "server.py"
spec = importlib.util.spec_from_file_location("blender_skills_server", SERVER)
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


def test_skill_catalog_is_present():
    names = {p.name for p in module._skill_dirs()}
    assert "blender-director" in names
    assert "animation" in names
    assert len(names) >= 90


def test_tool_catalog_has_expected_tools():
    names = {t["name"] for t in module._tool_specs()}
    assert {"list_blender_skills", "search_blender_skills", "read_blender_skill",
            "read_blender_reference", "recommend_blender_workflow"} <= names


def test_read_skill():
    result = module._call_tool("read_blender_skill", {"skill": "animation"})
    assert "content" in result
    assert "animation" in result["content"][0]["text"].lower()


def test_reject_path_traversal():
    try:
        module._call_tool("read_blender_reference", {"skill":"animation","path":"../../README.md"})
    except (ValueError, FileNotFoundError):
        return
    raise AssertionError("Path traversal should be rejected")


def test_jsonrpc_initialize():
    result = module._handle({"jsonrpc":"2.0","id":1,"method":"initialize","params":{}})
    assert result["result"]["serverInfo"]["name"] == "blender-skills-mcp"
