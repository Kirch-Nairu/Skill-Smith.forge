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
        self.assertFalse(result["planning_only"])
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
        self.assertTrue(result["planning_only"])
        self.assertEqual(result["status"], "PLANNING_ONLY_CREATED_NOT_INSTALLED")
        self.assertIn("PLANNING_ONLY; do not execute", result["markdown"])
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

    def test_lazy_storage_initialization(self):
        server.cleanup_storage()
        self.assertIsNone(server.root)
        self.assertEqual(server.list_capsules()["capsules"], [])
        self.assertEqual(server.retire_capsule("nonexistent")["directory_removal"], "UNKNOWN_CAPSULE")
        self.assertIsNone(server.root)
        result = create()
        self.assertIsNotNone(server.root)
        self.assertTrue(Path(result["local_path"]).is_file())

    def test_unverified_case_normalization(self):
        result = create(
            branch=" unverified ",
            source_sha="Unverified",
            authority_reference="unverified",
            task_owner="UNVERIFIED",
        )
        cid = result["capsule_id"]
        mission_record = server.capsules[cid]["mission"]
        self.assertEqual(mission_record["branch"], "UNVERIFIED")
        self.assertEqual(mission_record["expected_sha"], "UNVERIFIED")
        self.assertEqual(mission_record["source_binding"], "UNVERIFIED")
        self.assertEqual(mission_record["authority_reference"], "UNVERIFIED")
        self.assertEqual(mission_record["authority_binding"], "UNVERIFIED")

    def test_safe_planning_defaults(self):
        result = server.create_capsule(
            task_id="Defaults_01",
            repository="example/project",
            objective="Verify fail-closed planning defaults",
            owned_scope=["docs/guide.md"],
            allowed_actions=["read assigned document"],
            forbidden_actions=["write outside assignment"],
            capability_gap="Missing source-specific workflow",
            coordination_benefit="Bounded single-mission procedure",
            sourced_procedure=[
                server.ProcedureStep(source="guide.md", action="Read the guide"),
                server.ProcedureStep(source="index.md", action="Reconcile the index"),
            ],
            acceptance_requirements=["Recorded reconciliation check"],
            stop_conditions=["Source revision changes"],
        )
        cid = result["capsule_id"]
        mission_record = server.capsules[cid]["mission"]
        self.assertEqual(mission_record["branch"], "UNVERIFIED")
        self.assertEqual(mission_record["expected_sha"], "UNVERIFIED")
        self.assertEqual(mission_record["source_binding"], "UNVERIFIED")
        self.assertEqual(mission_record["authority_binding"], "UNVERIFIED")
        self.assertEqual(mission_record["existing_skills_considered"], [])
        self.assertEqual(server.capsules[cid]["evidence"], [])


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
                # Validate evidence while the capsule is still live, independently
                # of the later retirement rejection. Compare both canonical and exported bytes.
                args = {"capsule_id": cid}
                before = await session.call_tool("read_capsule", args)
                self.assertFalse(before.isError, before)
                path = Path(before.structuredContent["local_path"])
                before_bytes = path.read_bytes()
                invalid_evidence = await session.call_tool("record_evidence", {
                    **args, "reference": "rejected-ref", "observation": "invalid-claim", "disposition": "PASS"})
                self.assertTrue(invalid_evidence.isError, invalid_evidence)
                after = await session.call_tool("read_capsule", args)
                self.assertFalse(after.isError, after)
                self.assertEqual(before.structuredContent, after.structuredContent)
                self.assertEqual(before_bytes, path.read_bytes())
                accepted = await session.call_tool("record_evidence", {
                    **args, "reference": "ref", "observation": "observed"})
                self.assertFalse(accepted.isError, accepted)
                self.assertEqual(accepted.structuredContent["evidence_count"], 1)
                listed = await session.call_tool("list_capsules", {})
                self.assertFalse(listed.isError, listed)
                self.assertEqual([c["capsule_id"] for c in listed.structuredContent["capsules"]], [cid])
                retired = await session.call_tool("retire_capsule", args)
                self.assertFalse(retired.isError, retired)
                self.assertEqual(retired.structuredContent["directory_removal"], "REMOVED")
                self.assertFalse(path.exists())
                invalid = await session.call_tool("read_capsule", args)
                self.assertTrue(invalid.isError)
                # Use a valid disposition so this rejection exercises retirement only.
                post_retirement = await session.call_tool("record_evidence", {
                    **args, "reference": "ref", "observation": "claim", "disposition": "REPORTED"})
                self.assertTrue(post_retirement.isError, post_retirement)
                listed = await session.call_tool("list_capsules", {})
                self.assertFalse(listed.isError, listed)
                self.assertEqual(listed.structuredContent["capsules"], [])


if __name__ == "__main__":
    unittest.main()
