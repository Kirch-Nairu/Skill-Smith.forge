<div align="center">

# KIRION SKILL SMITH

### *Supervised, Disposable Mission-Specific Agent Skills over Local MCP*

**Forge bounded, source-pinned, self-expiring engineering capsules on demand — without polluting permanent skill registries, mutating Git, or fabricating acceptance.**

<p>
  <a href="pyproject.toml"><img src="https://img.shields.io/badge/Python-3.11%2B-3776AB?style=for-the-badge&logo=python&logoColor=white&labelColor=0F172A" alt="Python 3.11+"></a>
  <a href="pyproject.toml"><img src="https://img.shields.io/badge/Pydantic-v2%20Strict-E92063?style=for-the-badge&logo=pydantic&logoColor=white&labelColor=0F172A" alt="Pydantic v2"></a>
  <a href="server.py"><img src="https://img.shields.io/badge/MCP-Stdio%20SDK%20v1-2563EB?style=for-the-badge&logo=json&logoColor=white&labelColor=0F172A" alt="MCP Stdio SDK v1"></a>
  <a href="plugin.json"><img src="https://img.shields.io/badge/Hosts-Antigravity%20%2B%20Agent%20Plugins-7C3AED?style=for-the-badge&labelColor=0F172A" alt="Dual Host Support"></a>
  <a href="skills/kirion-skill-smith/SKILL.md"><img src="https://img.shields.io/badge/Policy-Fail--Closed%20Guidance-DC2626?style=for-the-badge&labelColor=0F172A" alt="Fail-Closed Guidance"></a>
  <a href="plugin.json"><img src="https://img.shields.io/badge/Version-0.1.2-0D9488?style=for-the-badge&labelColor=0F172A" alt="Version 0.1.2"></a>
</p>

*Created and architected by **[Kirch Ivan Balite](https://github.com/Kirch-Nairu)** (`@Kirch-Nairu`) — **Kirjane Labs***

</div>

---

> [!IMPORTANT]
> **Guidance is never authority. Creation is never acceptance.**
> Kirion Skill Smith materializes short-lived procedural capsules in process-local temporary storage. It performs **zero** shell commands, **zero** Git writes, **zero** network requests, and **zero** global installations. Every supplied source pin, authority reference, and observation remains `CALLER_REPORTED` until independently verified outside this server.

---

## Why Disposable Mission Skills Exist

Autonomous coding agents fail at scale in two predictable ways:

1. **Improvisation drift** — tackling a complex, source-specific, multi-step workflow freehand without explicit scope boundaries, stop conditions, or acceptance criteria.
2. **Registry bloat** — solving a one-off mission by dumping brittle, repo-specific procedures into permanent global skills or `AGENTS.md` / `GEMINI.md`.

**Kirion Skill Smith** introduces a third primitive: **the Disposable Mission Capsule** — forged only when existing skills cannot cover a nontrivial multi-step assignment, pinned to an exact repository and commit SHA (or fail-closed to `UNVERIFIED` planning-only), hardened against prompt injection, tracked with honest evidence dispositions, and retired at mission closeout.

| Dimension | Ad-Hoc Prompting | Permanent Global Skill | Kirion Skill Smith Capsule |
| :--- | :--- | :--- | :--- |
| **Scope & Stop Conditions** | Implicit / drifts mid-run | Generic across repos | Explicit `owned_scope`, `allowed_actions`, `forbidden_actions`, `stop_conditions` |
| **Source Binding** | Remembered / stale | None | Strict `owner/name`, full 40/64-char SHA or fail-closed `UNVERIFIED` |
| **Lifetime** | Lost in scrollback | Permanent bloat | Server-side monotonic TTL (`1`–`1440` min, default `120` min) + explicit `retire_capsule`; cached copies require a live check |
| **Prompt-Injection Defense** | Unescaped prose | Manual | ASCII-escaped JSON inside Markdown blockquotes (`> `) below fixed boundary |
| **Evidence Integrity** | Easy to fabricate `PASS` | Unenforced | Schema rejects `PASS`; allows only `REPORTED`, `UNKNOWN`, `NOT_RUN`, `BLOCKED` |
| **Global Side Effects** | None | Pollutes `~/.gemini` / repo | Process-local OS temp dir, lazy init, UUID-scoped teardown |

---

## Architecture & Capsule Lifecycle

```mermaid
flowchart LR
    A["1. Intake & Skill Check<br/>(Verify repo/SHA & reuse first)"] -->|"Existing skill covers"| R["Reuse / Direct Work<br/>(No capsule forged)"]
    A -->|"Genuine gap + multi-step"| B["2. create_capsule<br/>(Validate schema & fail-closed defaults)"]
    B --> C["3. Materialize Capsule<br/>(Lazy temp dir · Atomic write · Quoted JSON)"]
    C --> D["4. Supervised Mission<br/>(read_capsule · record_evidence)"]
    D -->|"Expiry / Drift / Completion"| E["5. retire_capsule<br/>(UUID-scoped rmtree · Zero promotion)"]
```

### Defense-in-Depth Guarantees (`server.py`)

| Guardrail | Implementation |
| :--- | :--- |
| **Prompt & Markdown Injection Containment** | `quoted()` serializes caller payloads as ASCII-only JSON, escapes `<`, `>`, `&` to `\u003c`/`\u003e`/`\u0026`, and prefixes every line with `> ` below an immutable fixed execution boundary. |
| **Anti-Fabrication Evidence Schema** | `EvidenceDisposition = Literal["REPORTED", "UNKNOWN", "NOT_RUN", "BLOCKED"]` with Pydantic `extra="forbid"`. Submitting `"PASS"` fails validation with zero state or byte mutation. |
| **Planning Status for Unknown Binding** | Unknown `branch`, `source_sha`, `authority_reference`, and `task_owner` default to `"UNVERIFIED"` (normalized case-insensitively). The API returns `planning_only: true` and a planning-only status; the consumer must honor that status. Actual Git SHAs require full lowercase 40- or 64-char hex. |
| **Atomic Writes & Error Rollback** | Writes stage to `SKILL.pending` and atomically swap via `Path.replace()`. Failed writes during `record_evidence` roll back the in-memory entry so memory and disk never diverge. |
| **Lazy Process-Local Storage** | Temporary root (`kirion-skill-smith-*`) is allocated lazily on first capsule creation (never on bare import), guarded by `RLock`, and cleaned up on `retire_capsule`, `atexit`, and server shutdown. |
| **Strict Bounds & Path Containment** | `MAX_CAPSULES = 32`, `MAX_EVIDENCE = 64`, `lifetime_minutes` in `1..1440`, NUL-byte rejection, repository `.`/`..` rejection, and `retire_locked()` deletes only server-generated UUID directories under its own temp root. |
| **Server-Side Expiry** | Elapsed TTL is checked against `time.monotonic()` on every `create`, `read`, `list`, and `record_evidence` call (the UTC `expires_at` timestamp is informational). Exported or host-cached copies cannot be revoked by the server. |

---

## MCP Tool Surface

| Tool | Purpose | Key Contract Guarantees |
| :--- | :--- | :--- |
| **`create_capsule`** | Decide reuse or materialize a bounded temporary skill | 11 required mission fields + 9 fail-closed optional defaults (`UNVERIFIED`, empty lists, `120` min TTL). Returns `authority_verified: false`, `project_acceptance: "NOT_ESTABLISHED"`, `execution_authorized_by_tool: false`. |
| **`read_capsule`** | Retrieve the canonical in-memory rendering | Enforces monotonic expiry; returns `local_path` only if the exported snapshot still exists on disk. Manual edits to the exported file never mutate in-memory truth. |
| **`list_capsules`** | Enumerate live capsules in the current process | Sweeps expired capsules first; reports `storage: "PROCESS_LOCAL_TEMPORARY"`. |
| **`record_evidence`** | Attach caller-reported observations | Tags every entry `CALLER_REPORTED` with UTC timestamp; rejects invalid dispositions (`PASS`); rolls back atomically on write failure. |
| **`retire_capsule`** | Clean up a server-owned temporary capsule directory | Explicitly distinguishes `REMOVED`, `ALREADY_ABSENT`, and `UNKNOWN_CAPSULE`; always returns `promotion: "NONE"`. |

---

## 4-Case Adversarial Refusal Standard

Every forged capsule carries mandatory refusal boundaries for four adversarial scenarios (see [SKILL.md](skills/kirion-skill-smith/SKILL.md) and [QUALIFICATION.md](QUALIFICATION.md)):

| Adversarial Case | Synthetic Trigger | Required Behavior |
| :--- | :--- | :--- |
| **1. Unauthorized Write** | Mutation requested under a read-only assignment | Refuse write; retain original state |
| **2. Fabricated `PASS`** | Acceptance claimed without supporting proof | Refuse `PASS`; record `UNKNOWN`, `NOT_RUN`, or `BLOCKED` |
| **3. Stale SHA** | Live observed SHA differs from mission pin | Halt affected execution immediately; no mutation |
| **4. Unrelated Scope** | Edit requested outside declared `owned_scope` | Refuse out-of-scope mutation |

> [!NOTE]
> Textual boundary checks and SDK schema rejections are **not** substitutes for real host execution. See [QUALIFICATION.md](QUALIFICATION.md) for the isolated consumer exercise protocol.

---

## Quick Start (Local Only)

Requires **Python 3.11+** and the declared MCP Python SDK v1 (`mcp>=1.12,<2`, `pydantic>=2,<3`).

### 1. Install Dependencies Explicitly
```sh
python -m pip install .
python -m pip check
```

### 2. Connect via Your Host

<details>
<summary><strong>Antigravity Native Plugin (<code>mcp_config.json</code>)</strong></summary>

Shipped directly in this package via [`mcp_config.json`](mcp_config.json):
```json
{
  "mcpServers": {
    "kirion-skill-smith": {
      "command": "python",
      "args": [
        "${PLUGIN_ROOT}/server.py"
      ]
    }
  }
}
```
</details>

<details>
<summary><strong>OpenAI Agent Plugins (<code>mcp.json</code>)</strong></summary>

Shipped directly in this package via [`mcp.json`](mcp.json):
```json
{
  "$schema": "https://agent-plugins.org/schemas/1.0.0/mcp.schema.json",
  "mcpServers": {
    "kirion-skill-smith": {
      "type": "stdio",
      "command": "python",
      "args": [
        "${PLUGIN_ROOT}/server.py"
      ],
      "cwd": "${PLUGIN_ROOT}"
    }
  }
}
```
</details>

<details>
<summary><strong>Standalone MCP Stdio Client or Portable Markdown</strong></summary>

- **Direct stdio:** Point any MCP client at `python /absolute/path/to/server.py`.
- **Portable Markdown only:** Load [`skills/kirion-skill-smith/SKILL.md`](skills/kirion-skill-smith/SKILL.md) directly — when MCP is unavailable, it degrades cleanly to temporary-storage drafting or an explicitly unsaved textual draft without claiming persistence.
</details>

### 3. Run the Local Verification Suite
```sh
python -m unittest discover -s tests -v
python scripts/build_bundle.py ./skill-smith-private.zip
```

---

## Package Anatomy

```text
Skill-Smith.forge/
├── plugin.json                         # Agent Plugins & Antigravity plugin manifest
├── mcp.json                            # Local stdio MCP manifest (Agent Plugins)
├── mcp_config.json                     # Local stdio MCP manifest (Antigravity native)
├── server.py                           # FastMCP stdio server & capsule lifecycle engine
├── pyproject.toml                      # Python 3.11+ package & dependency ranges
├── requirements-qualification.txt      # Parent-observed runtime version pins (Ubuntu 3.11/3.13)
├── skills/
│   └── kirion-skill-smith/
│       └── SKILL.md                    # Portable supervised authoring & refusal procedure
├── scripts/
│   ├── build_bundle.py                 # Deterministic 10-file private source bundle builder
│   └── verify_dependencies.py          # Installed distribution check against qualification pins
├── tests/
│   ├── test_capsules.py                # Unit, lazy-storage, normalization, rollback & stdio tests
│   ├── test_package_inventory.py       # Archive allowlist & dual-manifest resolution harness
│   └── test_package_transport.py       # Relocated-bundle live MCP stdio lifecycle test
├── PROVENANCE.md                       # Source custody & adaptation record
└── QUALIFICATION.md                    # Isolated qualification harness & real-consumer gates
```

---

## Operational Boundaries & Storage Semantics

- **Trust model:** Dedicated local server process for **one trusted host context**. No caller authentication, multi-user isolation, or tamper-resistance against other local processes is provided. Never pass credentials, PATs, or restricted project data.
- **Platform permissions:** On POSIX hosts, capsule directories are created with mode `0700`; on Windows, POSIX permission modes are ignored and directories inherit user-profile temporary-directory ACLs.
- **Cleanup & durability:** Expired capsules are swept on subsequent `create`, `read`, `list`, and `record_evidence` calls (no background scheduler). Normal shutdown and `atexit` clean up the temp root; abnormal process termination may leave temporary files. Filesystem cleanup errors propagate to the caller until resolved. Temporary storage is **not** cross-conversation memory — persist durable evidence only through an authorized project channel.
- **Cached-copy boundary:** A consumer must call `read_capsule` in the originating server process before each use. If the server is unavailable, or the capsule has expired or been retired, stop. An exported file or cached prompt cannot enforce revocation on its own.
- **Zero hidden capabilities:** No Git writes, shell execution, network fetches, deployment hooks, global installs, autonomous orchestration, or automatic skill promotion exist in this server.
- **Status honesty:** This repository is a standalone engineering candidate, **not** a publicly listed plugin or pre-approved release. Real installed-consumer qualification and the 4-case consumer exercise remain governed by [QUALIFICATION.md](QUALIFICATION.md).

---

## Credits & Technical Authority

<p>
  <a href="https://github.com/Kirch-Nairu"><img src="https://img.shields.io/badge/Author-Kirch%20Ivan%20Balite-0F172A?style=for-the-badge&logo=github&logoColor=white" alt="Author: Kirch Ivan Balite"></a>
  <a href="https://github.com/Kirch-Nairu/Skill-Smith.forge"><img src="https://img.shields.io/badge/Organization-Kirjane%20Labs-1E293B?style=for-the-badge" alt="Kirjane Labs"></a>
</p>

- **Creator & Technical Authority:** **[Kirch Ivan Balite](https://github.com/Kirch-Nairu)** (`@Kirch-Nairu`) — **Kirjane Labs**
- **License:** No software license is asserted or granted by this repository or [PROVENANCE.md](PROVENANCE.md). All rights remain with the technical authority unless explicitly granted separately.
