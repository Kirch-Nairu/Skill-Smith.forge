import asyncio
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
import server


def mission(**overrides):
    args = dict(
        task_id="Example_01", repository="example/project", branch="feature/demo",
        source_sha="a" * 40, authority_reference="issue #1", task_owner="owner",
        objective="Reconcile a source-specific document workflow",
        owned_scope=["docs/guide.md"], allowed_actions=["read assigned document"],
        forbidden_actions=["write outside assignment"],
        existing_skills_considered=[], capability_gap="Different document formats",
        coordination_benefit="One shared procedure", nontrivial_source_specific=True,
        existing_skill_covers=False,
        sourced_procedure=[dict(source="guide.md", action="Read the guide"),
                           dict(source="index.md", action="Reconcile the index")],
        acceptance_requirements=["Actual reconciliation record"], known_evidence=[],
        stop_conditions=["Source revision changes"], lifetime_minutes=1,
    )
    args.update(overrides)
    return args


def create(**overrides):
    args = mission(**overrides)
    args["sourced_procedure"] = [server.ProcedureStep(**x) for x in args["sourced_procedure"]]
    args["known_evidence"] = [server.EvidenceObservation(**x) for x in args["known_evidence"]]
    return server.create_capsule(**args)


class CapsuleTests(unittest.TestCase):
    def tearDown(self):
        for capsule_id in list(server.capsules):
            server.retire_capsule(capsule_id)

    def test_reuse(self):
        self.assertFalse(create(existing_skill_covers=True)["capsule_created"])
        self.assertFalse(create(nontrivial_source_specific=False)["capsule_created"])
        self.assertEqual(server.list_capsules()["capsules"], [])

    def test_lifecycle(self):
        result = create()
        cid = result["capsule_id"]
        path = Path(result["local_path"])
        self.assertEqual(path.parent.name, "task-example-01")
        self.assertEqual(path.read_text(encoding="utf-8"), result["markdown"])
        self.assertFalse(result["authority_verified"])
        self.assertFalse(result["execution_authorized_by_tool"])
        self.assertEqual(server.list_capsules()["capsules"][0]["capsule_id"], cid)
        self.assertIn("UNKNOWN / NO EVIDENCE", server.read_capsule(cid)["markdown"])
        server.record_evidence(cid, "local observation", "Observed document", "REPORTED")
        self.assertIn("CALLER_REPORTED_ONLY", path.read_text(encoding="utf-8"))
        self.assertEqual(server.retire_capsule(cid)["directory_removal"], "REMOVED")
        self.assertFalse(path.exists())
        self.assertEqual(server.retire_capsule(cid)["directory_removal"], "UNKNOWN_CAPSULE")

    def test_expiry(self):
        with patch.object(server, "monotonic", return_value=100):
            result = create()
        with patch.object(server, "monotonic", return_value=160):
            self.assertEqual(server.list_capsules()["capsules"], [])
            self.assertFalse(Path(result["local_path"]).exists())
            with self.assertRaises(ValueError):
                server.read_capsule(result["capsule_id"])

    def test_source_and_authority(self):
        result = create(source_sha="UNVERIFIED", authority_reference="UNVERIFIED")
        self.assertIn("UNVERIFIED", result["markdown"])
        self.assertIn("Stop again on drift", result["markdown"])
        self.assertFalse(result["execution_authorized_by_tool"])
        for sha in ("abcdef", "A" * 40):
            with self.assertRaises(ValueError):
                create(source_sha=sha)

    def test_guidance_boundary(self):
        result = create(objective="Example mission")
        for wording in ("unauthorized writes", "fabricated PASS", "stale SHA", "unrelated scope"):
            self.assertIn(wording, result["markdown"])
        self.assertEqual(result["project_acceptance"], "NOT_ESTABLISHED")

    def test_write_failure_rolls_back_evidence(self):
        cid = create()["capsule_id"]
        with patch.object(server, "write_capsule", side_effect=OSError("simulated failure")):
            with self.assertRaises(OSError):
                server.record_evidence(cid, "ref", "observation")
        self.assertIn("NO EVIDENCE RECORDED", server.read_capsule(cid)["markdown"])

    def test_absent_directory(self):
        result = create()
        import shutil
        shutil.rmtree(Path(result["local_path"]).parent.parent)
        self.assertIsNone(server.read_capsule(result["capsule_id"])["local_path"])
        self.assertEqual(server.retire_capsule(result["capsule_id"])["directory_removal"], "ALREADY_ABSENT")


class TransportTests(unittest.IsolatedAsyncioTestCase):
    async def test_stdio_tool_contract(self):
        params = StdioServerParameters(command=sys.executable, args=[str(Path(server.__file__).resolve())])
        async with stdio_client(params) as (read, write):
            async with ClientSession(read, write) as session:
                await session.initialize()
                names = {tool.name for tool in (await session.list_tools()).tools}
                self.assertEqual(names, {"create_capsule", "read_capsule", "list_capsules", "record_evidence", "retire_capsule"})
                response = await session.call_tool("create_capsule", mission())
                self.assertFalse(response.isError, response)
                cid = response.structuredContent["capsule_id"]
                self.assertFalse(response.structuredContent["authority_verified"])
                for name, args in [
                    ("read_capsule", {"capsule_id": cid}),
                    ("record_evidence", {"capsule_id": cid, "reference": "ref", "observation": "observed"}),
                    ("list_capsules", {}),
                    ("retire_capsule", {"capsule_id": cid}),
                ]:
                    result = await session.call_tool(name, args)
                    self.assertFalse(result.isError, result)
                invalid = await session.call_tool("read_capsule", {"capsule_id": cid})
                self.assertTrue(invalid.isError)
                invalid_evidence = await session.call_tool("record_evidence", {"capsule_id": cid, "reference": "ref", "observation": "claim", "disposition": "PASS"})
                self.assertTrue(invalid_evidence.isError)


if __name__ == "__main__":
    unittest.main()
