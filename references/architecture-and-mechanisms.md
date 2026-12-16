# Architecture and Agent Mechanisms

## Software-engineering model

A skill is a version-controlled software artifact composed of `SKILL.md` and optional `references/`, `scripts/`, and `assets/` files. Its structural anatomy maps inputs (user request, reference files, bundled scripts) through ordered procedure steps in `SKILL.md` to produced artifacts. Conventional software principles apply, adapted for probabilistic runtime selection:

- **Static module form vs. probabilistic dispatch**: Like a module with static members, a skill exposes a public interface (`name` and `description` in YAML frontmatter) separated from its deferred implementation (`SKILL.md` body and bundled resources). Unlike deterministic method dispatch, the runtime selects skills probabilistically by matching descriptions, so crisp interfaces and evaluation cases carry the weight of a type system.
- **Single responsibility and cohesion**: Scope each skill to one coherent class of tasks so its description stays sharp, and group each reference file around a single concern.
- **Low coupling**: Minimize dependencies on other skills' internal behavior or output formats and avoid hidden reliance on mutable shared state. Whenever one skill invokes another skill or external tool, declare that dependency explicitly.
- **Resource economy**: The context window is shared with the system prompt, conversation history, tool definitions, and every skill's metadata. Spend tokens only where they earn their place.
- **Behavioral evaluation over unit tests**: Skill prose is inert text until a model reads it, so prose cannot be unit-tested in isolation. Evaluate prose across multiple runs using pass rates and expected-behavior rubrics, while unit-testing bundled scripts deterministically like ordinary code.

## Three-level staged loading

Skills use progressive disclosure across three loading stages:

| Stage | Payload | When loaded | Context budget |
| :--- | :--- | :--- | :--- |
| **Level 1: Metadata** | `name` and `description` from frontmatter | Always resident at session startup | ~100 tokens per skill |
| **Level 2: Instructions** | Full `SKILL.md` markdown body | On activation when task matches description or user invokes by name | Under 500 lines (~5,000 tokens) |
| **Level 3: Bundled resources** | Files in `references/`, `scripts/`, `assets/` | On demand when instructions direct the agent to read or run them | No fixed limit; zero cost until accessed |

Executing a bundled script keeps its source out of context; only stdout and exit status consume tokens. Unread reference files and large datasets incur zero context penalty until accessed.

Skills have two invocation paths: **automatic invocation** (probabilistic matching against descriptions) and **direct invocation** (deterministic triggering by name, though body adherence remains advisory).

## Choosing the right mechanism

Classify every customization requirement along two axes: **who decides it runs** (model, user, or runtime) and **what guarantee it provides** (advisory or deterministic/blocking). These axes correlate because only runtime-controlled mechanisms enforce deterministic or blocking behavior:

| Mechanism | Who decides it runs | Execution guarantee | Best suited for |
| :--- | :--- | :--- | :--- |
| **Skill** | Model (probabilistic) or user | Advisory | Judgment-dependent procedures, domain rules, and multi-file toolkits |
| **Project rules file** | Runtime (always loaded in scope, e.g., `AGENTS.md`) | Advisory (notable exception: always loaded, still advisory) | Brief, universal repo conventions needed across every turn |
| **Explicit user command** | User (deterministic invocation) | Advisory | Single-file workflows that must run only when explicitly requested by name |
| **Lifecycle hook** | Runtime at fixed events | Deterministic / blocking (only mechanism able to block an action) | Unconditional invariants, formatters, pre-commit gates, and safety blocks |
| **External tool / MCP** | Model via tool call | Deterministic external operation | Live APIs, databases, and structured service integrations |
| **Subagent** | Model delegation | Advisory in isolated context | Parallel research, specialized tool scoping, or noisy subtasks |

**Command-to-skill continuum**: Explicit user commands and skills sit on one spectrum. The command end is a single prompt file invoked deliberately by name; the skill end adds automatic description matching, staged loading, and bundled reference files or scripts.

## Skills vs. lifecycle hooks

- **Put it in a skill** when behavior relies on context, domain heuristics, or multi-step reasoning.
- **Put it in a lifecycle hook** when an action must execute unconditionally at a runtime boundary—such as loading context at session start, inspecting or blocking a pending call via a **pre-tool hook**, checking or formatting outputs via a **post-tool hook**, or validating state upon turn completion.

Firm prose inside `SKILL.md` ("ALWAYS format before committing") remains advisory and can be skipped under context pressure. Only a pre-tool hook can deterministically inspect and block an action before execution.

## Third-party trust audit

Treat any third-party skill as an untrusted software dependency operating with the agent's filesystem, shell, and network permissions. Before installing, running, or modifying an external skill:

1. Read `SKILL.md`, every bundled script, and every reference or template file in full.
2. Verify every command, path, and dependency matches the skill's stated scope.
3. Inspect all external URLs or network calls; fetching remote instructions or data at runtime creates prompt-injection and post-trust mutation risks.
4. Reject or isolate skills requesting unnecessary file reads, credential access, or outbound transfers.
