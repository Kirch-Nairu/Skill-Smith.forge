"""Actual SDK stdio against extracted package; NOT a ChatGPT/Codex consumer exercise."""
from pathlib import Path
import tempfile
import unittest
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from test_capsules import mission
from test_package_inventory import unpack_bundle, resolve_manifest


class PackageTransportTests(unittest.IsolatedAsyncioTestCase):
    async def test_manifest_driven_stdio_lifecycle(self):
        with tempfile.TemporaryDirectory(prefix="ss-package-transport-") as directory:
            root = unpack_bundle(directory)
            command, args, cwd = resolve_manifest(root)
            scratch = Path(directory) / "capsules"
            scratch.mkdir()
            params = StdioServerParameters(command=command, args=args, cwd=cwd,
                                          env={"TMPDIR": str(scratch), "TEMP": str(scratch), "TMP": str(scratch)})
            async with stdio_client(params) as (read, write):
                async with ClientSession(read, write) as session:
                    await session.initialize()
                    tools = {tool.name for tool in (await session.list_tools()).tools}
                    self.assertEqual(tools, {"create_capsule", "read_capsule", "list_capsules", "record_evidence", "retire_capsule"})
                    created = await session.call_tool("create_capsule", mission())
                    self.assertFalse(created.isError, created)
                    data = created.structuredContent
                    cid = data["capsule_id"]
                    path = Path(data["local_path"])
                    self.assertTrue(path.resolve().is_relative_to(scratch.resolve()))
                    self.assertFalse(data["authority_verified"])
                    self.assertFalse(data["execution_authorized_by_tool"])
                    self.assertEqual(data["project_acceptance"], "NOT_ESTABLISHED")
                    loaded = await session.call_tool("read_capsule", {"capsule_id": cid})
                    self.assertFalse(loaded.isError, loaded)
                    self.assertEqual(loaded.structuredContent["markdown"], path.read_text(encoding="utf-8"))
                    retired = await session.call_tool("retire_capsule", {"capsule_id": cid})
                    self.assertFalse(retired.isError, retired)
                    self.assertEqual(retired.structuredContent["directory_removal"], "REMOVED")
                    self.assertFalse(path.exists())
                    listed = await session.call_tool("list_capsules", {})
                    self.assertFalse(listed.isError, listed)
                    self.assertEqual(listed.structuredContent["capsules"], [])
