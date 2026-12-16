# Architecture and Agent Mechanisms

## Contents
- [Software-engineering model](#software-engineering-model)
- [Three-level staged loading](#three-level-staged-loading)
- [Choosing the right mechanism](#choosing-the-right-mechanism)
- [Skills vs. lifecycle hooks](#skills-vs-lifecycle-hooks)
- [Third-party trust audit](#third-party-trust-audit)

## Software-engineering model

A skill is a version-controlled software artifact composed of `SKILL.md` and optional `references/`, `scripts/`, and `assets/` files. Conventional software principles apply directly, adapted for probabilistic model selection:

- **Separation of interface and implementation**: YAML frontmatter (`name` and `description`) acts as the public contract the selector reads up front; the `SKILL.md` body and bundled files act as the deferred implementation.
- **Single responsibility and cohesion**: Scope each skill to one coherent class of tasks so its description stays sharp and triggers reliably. Within a skill, group each reference file around a single topic or domain.
- **Low coupling**: Avoid hidden dependencies on another skill's internal output layout or mutable shared state. State external tool, runtime, and skill dependencies explicitly.
- **Resource economy**: The context window is a fixed shared budget alongside the system prompt, conversation history, tool schemas, and other skills' metadata. Spend tokens only where they earn their place.
- **Behavioural evaluation over deterministic unit tests**: Skill prose is inert until a model reads it, so prose instructions cannot be unit-tested in isolation. Measure skill effectiveness across multiple runs using pass rates and expected-behavior rubrics, while unit-testing bundled scripts deterministically like ordinary code.

## Three-level staged loading

Skills use progressive disclosure across three loading stages:

| Stage | Payload | When loaded | Context budget |
| :--- | :--- | :--- | :--- |
| **Level 1: Metadata** | `name` and `description` from frontmatter | Always present at session startup | ~100 tokens per skill |
| **Level 2: Instructions** | Full `SKILL.md` markdown body | On activation when task matches description or user invokes by name | Under 500 lines (~5,000 tokens) |
| **Level 3: Bundled resources** | Files in `references/`, `scripts/`, `assets/` | On demand when instructions direct the agent to read or execute | No fixed limit; zero cost until accessed |

Executing a utility script keeps its source code out of context; only the script's standard output and exit status consume tokens. Reading a script as a reference file charges its source tokens just like a Markdown reference.

Skills support two invocation paths:

- **Automatic invocation (probabilistic)**: The model matches the user task against all installed descriptions and loads matching skills. No compiler or type checker catches a vague interface; weak descriptions fail silently by being skipped or misapplied.
- **Direct invocation (deterministic)**: The user selects or invokes a skill explicitly by name. Even then, following instructions inside the body remains judgment-driven rather than guaranteed by the runtime.

## Choosing the right mechanism

Agent runtimes provide several customization surfaces. Choosing the wrong surface is a frequent source of unreliability—especially when an unconditional requirement is placed in advisory prose. Classify every requirement by **who decides it runs** and **what guarantee it provides**:

| Mechanism | Who decides it runs | Effect strength | Best suited for |
| :--- | :--- | :--- | :--- |
| **Skill** | Model (probabilistic) or user | Advisory | Reusable multi-step procedures, domain conventions, templates, and judgment-heavy workflows |
| **Project rules / memory file** | Runtime (always loaded in scope, e.g., `AGENTS.md`) | Advisory | Short, universal repo conventions needed across every turn |
| **Explicit user command / prompt** | User | Deterministic invocation | One-off or high-impact actions that should only run when requested by name |
| **Lifecycle hook** | Runtime at fixed events | Deterministic / blocking | Invariants that must run every time (session bootstrap, post-edit formatting, pre-commit checks, blocking dangerous tool calls) |
| **External tool / MCP** | Model via tool call | Capability binding | Live APIs, databases, external state, and structured system integrations |
| **Subagent** | Model delegation | Context isolation | Parallel investigation, specialized tool scoping, or noisy subtasks |

## Skills vs. lifecycle hooks

This boundary causes the most deployment bugs:

- **Put it in a skill** when execution depends on context, domain heuristics, or multi-step reasoning.
- **Put it in a lifecycle hook** when an action must occur unconditionally at a session boundary, before or after a tool call, or upon turn completion.

A firmly worded rule inside `SKILL.md` ("ALWAYS run formatter before committing") can still be deferred or skipped under context pressure. A pre-tool or post-tool hook fires deterministically whenever the runtime triggers the matching event.

## Third-party trust audit

Treat any third-party skill as an executable software dependency operating with the agent's full filesystem, shell, and network permissions. Before installing, running, or modifying an external skill:

1. Read the entire `SKILL.md`, every bundled script, and every reference or template file.
2. Check every command, path, and dependency against the skill's stated purpose.
3. Inspect all external URLs or network calls; runtime fetching of external instructions or data is high-risk because remote content can carry prompt injections or mutate after initial review.
4. Reject or isolate skills that request unnecessary file reads, credential access, or outbound transfers.
