<div align="center">

# KIRION / SKILL SMITH

**FORGE ARSENAL · DISPOSABLE MISSION ENGINEERING**

*Forge only what the mission demands. Bind it to authority. Retire it when the work ends.*

![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB?style=for-the-badge&logo=python&logoColor=white)
![MCP](https://img.shields.io/badge/MCP-stdio-171717?style=for-the-badge)
![Agent Skills](https://img.shields.io/badge/Agent_Skills-SKILL.md-805AD5?style=for-the-badge)
![Forge](https://img.shields.io/badge/OperationForge-Supervised-B45309?style=for-the-badge)

![Scope](https://img.shields.io/badge/Scope-Single_Mission-475569?style=flat-square)
![Storage](https://img.shields.io/badge/Storage-Temporary-475569?style=flat-square)
![Authority](https://img.shields.io/badge/Authority-External-475569?style=flat-square)
![Tools](https://img.shields.io/badge/MCP_Tools-5-2563EB?style=flat-square)
![Status](https://img.shields.io/badge/Release-Source_Candidate-EAB308?style=flat-square)
![Deployment](https://img.shields.io/badge/Deployment-Not_Hosted-64748B?style=flat-square)
![Promotion](https://img.shields.io/badge/Promotion-Manual-64748B?style=flat-square)

[Architecture](#mission-lifecycle) · [Tools](#mcp-tools) · [Local use](#local-use) · [Authority](#storage-and-authority) · [Provenance](PROVENANCE.md)

</div>

---

> **THE SMITH'S DOCTRINE** — Reuse before invention. Evidence before acceptance. Authority before execution. Retirement before promotion.

## Mission profile

A supervised, disposable mission-skill authoring tool extracted from the Kirion Forge methodology. It creates temporary Agent Skills for source-specific tasks that existing procedures cannot adequately cover.

## What it does

- The authoring skill directs reuse or direct engineering when adequate; the MCP materializer relies on the caller's reported coverage and justification. If the decision is reuse, no tool invocation is necessary.
- Produces a SKILL.md containing the task identity, source binding, authority reference, owned scope, procedure, acceptance requirements, evidence, stop conditions and expiry.
- Keeps all generated artifacts in a process-local temporary directory and provides explicit retirement.
- Separates reported evidence from independent acceptance. It grants no engineering authority and does not run the generated procedure.


## Mission lifecycle

```mermaid
flowchart TD
    A[Mission arrives] --> B{Existing skill adequate?}
    B -->|Yes| C[Reuse or direct engineering]
    B -->|No| D[Host establishes scope and source binding]
    D --> E[Materialize temporary capsule]
    E --> F[Authorized external execution]
    F --> G[Record reported evidence]
    G --> H[Retire capsule]
    E --> I[Expiry checked on subsequent calls]
    I --> H
```

The Smith authors the mission instrument; it does not execute the mission, authenticate its operator, or grant acceptance.

## Qualification record

[Historical qualification run](https://github.com/Kirch-Nairu/Skill-Smith.forge/actions/runs/48996918745) — inspect the exact run SHA and results in GitHub Actions. Runtime qualification is distinct from host installation, independent acceptance and release approval.


## Package layout

    plugin.json                         Agent Plugins manifest
    mcp.json                            Local stdio MCP configuration
    skills/kirion-skill-smith/SKILL.md    Portable authoring procedure
    server.py                           MCP lifecycle implementation
    pyproject.toml                      Python dependency declaration
    PROVENANCE.md                       Source revision and adaptation record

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

To use the server directly, configure an MCP client to invoke python with the absolute path to server.py over stdio. The packaged mcp.json uses the plugin-root placeholder and requires a host that supports local execution and that placeholder. No server is deployed, and no dependencies are bundled or silently installed.

The skill can also be read directly as portable Markdown by any compatible agent host. A browser-only ChatGPT conversation cannot launch this local process merely by reading this repository. No hosted endpoint, public plugin listing, or account installation is supplied. Local MCP submissions may require separate host approval and packaged dependencies; this repository is source only, not a ready-to-submit distributable.

## Storage and authority

Generated capsules are stored under an OS temporary directory allocated per process. The directory layout is a unique capsule ID containing a skill directory whose name matches its SKILL.md frontmatter. Default lifetime is 120 minutes; maximum is 24 hours. Elapsed lifetime uses a monotonic clock; the UTC expiry is informational. Expired capsules are removed on subsequent create, read, list or evidence-recording calls, not by a background scheduler. Normal server shutdown attempts cleanup; abnormal termination may leave temporary files. Explicit retirement is the normal closeout. Retirement distinguishes removal, an already absent directory, and an unknown capsule. Filesystem cleanup errors surface to the caller and may prevent other tool calls until cleanup succeeds; there is no guarantee of deletion on failure. Use a dedicated server process for a single trusted host context; no multi-user isolation or access authentication is provided. Do not enter credentials or restricted material. The local file is an exported snapshot of the server's in-memory record; manual edits do not update that record. read_capsule returns the canonical in-memory rendering and a local path only if the exported file exists. A missing evidence record means UNKNOWN, not proof that work was never run. No tamper-resistance against other local processes is claimed.

There are no Git writes, shell execution tools, network fetches, deployment tools, persistent registries, global installation hooks, autonomous orchestration or promotion tools in this server. Actual project authority and live Git state must be established externally. Any separately authorized repository commit of a capsule is outside this package.

The original Skill Smith includes a negative exercise covering unauthorized mutation, fabricated PASS, stale SHA and unrelated scope. That remains part of the authoring instructions; it is not an independently executed test or a runtime attestation.

See PROVENANCE.md for the canonical source pin. This is a standalone source candidate, not an accepted Arsenal release.
