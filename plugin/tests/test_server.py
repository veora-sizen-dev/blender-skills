import importlib.util
import unittest
from pathlib import Path

SERVER = Path(__file__).resolve().parents[1] / "server.py"
spec = importlib.util.spec_from_file_location("blender_skills_server", SERVER)
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


class BlenderSkillsPluginTests(unittest.TestCase):
    def test_skill_catalog_is_present(self):
        names = {p.name for p in module._skill_dirs()}
        self.assertIn("blender-director", names)
        self.assertIn("animation", names)
        self.assertGreaterEqual(len(names), 90)

    def test_tool_catalog_has_expected_tools(self):
        names = {t["name"] for t in module._tool_specs()}
        self.assertTrue({"list_blender_skills", "search_blender_skills", "read_blender_skill",
                         "read_blender_reference", "recommend_blender_workflow"} <= names)

    def test_read_skill(self):
        result = module._call_tool("read_blender_skill", {"skill": "animation"})
        self.assertIn("content", result)
        self.assertIn("animation", result["content"][0]["text"].lower())

    def test_reject_path_traversal(self):
        with self.assertRaises((ValueError, FileNotFoundError)):
            module._call_tool("read_blender_reference", {"skill": "animation", "path": "../../README.md"})

    def test_jsonrpc_initialize(self):
        result = module._handle({"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}})
        self.assertEqual(result["result"]["serverInfo"]["name"], "blender-skills-mcp")


if __name__ == "__main__":
    unittest.main()
