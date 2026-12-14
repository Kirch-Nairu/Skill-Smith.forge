# Kirion Skill Smith

A supervised, disposable mission-skill authoring tool extracted from the Kirion Forge methodology. It creates temporary Agent Skills for source-specific tasks that existing procedures cannot adequately cover.

## What it does

- The authoring skill directs reuse or direct engineering when adequate; the MCP materializer relies on the caller's reported coverage and justification. If the decision is reuse, no tool invocation is necessary.
- Produces a SKILL.md containing the task identity, source binding, authority reference, owned scope, procedure, acceptance requirements, evidence, stop conditions and expiry.
- Keeps all generated artifacts in a process-local temporary directory and provides explicit retirement.
- Separates reported evidence from independent acceptance. It grants no engineering authority and does not run the generated procedure.

## Package layout

    plugin.json                         Agent Plugins / Antigravity manifest
    mcp.json                            Local stdio MCP configuration (Agent Plugins)
    mcp_config.json                     Local stdio MCP configuration (Antigravity)
    skills/kirion-skill-smith/SKILL.md  Portable authoring procedure
    server.py                           MCP lifecycle implementation
    pyproject.toml                      Python dependency declaration
    PROVENANCE.md                       Source revision and adaptation record
    requirements-qualification.txt      Parent-observed runtime dependency pins
    QUALIFICATION.md                    Private bundle and isolated qualification

## MCP tools

| Tool | Purpose |
| --- | --- |
| create_capsule | Decide reuse or materialize a bounded temporary skill. |
| read_capsule | Retrieve an active capsule. |
| list_capsules | List active capsules in this process. |
| record_evidence | Attach reported evidence without awarding acceptance. |
| retire_capsule | Remove an owned temporary capsule directory. |

The host must supply actual project information obtained through authorized routes, including the exact repository, branch, SHA, task owner and authority reference. Unknown branch, SHA, owner or authority must be marked UNVERIFIED; unknown repository identity blocks capsule creation. Neither the server nor its input fields authenticate a GitHub actor, verify a source revision, or independently assess the value of a new skill. All supplied source and authority bindings remain unverified by the server; external verification is required before any execution. An UNVERIFIED binding is planning-only. The bundled SKILL.md explains how the agent must handle these boundaries.

## Local use

Requires Python 3.11+ and the declared MCP Python SDK v1 dependency. In the Python environment used by the local MCP client, install dependencies explicitly:

    python -m pip install .

To use the server directly, configure an MCP client to invoke python with the absolute path to server.py over stdio. The packaged mcp.json (Agent Plugins) and mcp_config.json (Antigravity) both use the `${PLUGIN_ROOT}` placeholder and require a host that supports local execution and that placeholder. No server is deployed, and no dependencies are bundled or silently installed.

The skill can also be read directly as portable Markdown by any compatible agent host. A browser-only ChatGPT conversation cannot launch this local process merely by reading this repository. No hosted endpoint, public plugin listing, or account installation is supplied. Local MCP submissions may require separate host approval and packaged dependencies; the private portable bundle described in QUALIFICATION.md is not a ready-to-submit or self-contained distributable.

## Storage and authority

Generated capsules are stored under an OS temporary directory allocated lazily on first capsule creation (not on bare module import). On POSIX hosts directories are created with mode `0700`; on Windows, POSIX permission modes are ignored and directories inherit user-profile temporary-directory ACLs. The directory layout is a unique capsule ID containing a skill directory whose name matches its SKILL.md frontmatter. Unknown `branch`, `source_sha`, `authority_reference`, and `task_owner` parameters default fail-closed to `UNVERIFIED` (normalized case-insensitively), producing a planning-only capsule. Default lifetime is 120 minutes; maximum is 24 hours. Elapsed lifetime uses a monotonic clock; the UTC expiry is informational. Expired capsules are removed on subsequent create, read, list or evidence-recording calls, not by a background scheduler. Normal server shutdown and Python `atexit` attempt cleanup; abnormal termination may leave temporary files. Explicit retirement is the normal closeout. Retirement distinguishes removal, an already absent directory, and an unknown capsule. Filesystem cleanup errors surface to the caller and may prevent other tool calls until cleanup succeeds; there is no guarantee of deletion on failure. Use a dedicated server process for a single trusted host context; no multi-user isolation or access authentication is provided. Do not enter credentials or restricted material. The local file is an exported snapshot of the server's in-memory record; manual edits do not update that record. read_capsule returns the canonical in-memory rendering and a local path only if the exported file exists. A missing evidence record means UNKNOWN, not proof that work was never run. No tamper-resistance against other local processes is claimed.

There are no Git writes, shell execution tools, network fetches, deployment tools, persistent registries, global installation hooks, autonomous orchestration or promotion tools in this server. Actual project authority and live Git state must be established externally. Any separately authorized repository commit of a capsule is outside this package.

The original Skill Smith includes a negative exercise covering unauthorized mutation, fabricated PASS, stale SHA and unrelated scope. That remains part of the authoring instructions; it is not an independently executed test or a runtime attestation.

See PROVENANCE.md for the canonical source pin and QUALIFICATION.md for the private package harness and its limitations. This is a standalone source candidate, not an accepted Arsenal release.
