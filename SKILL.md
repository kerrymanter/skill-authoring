---
name: skill-authoring
description: Authors, structures, validates, evaluates, and revises Agent Skills (SKILL.md, bundled references, and utility scripts) using software-engineering principles and progressive disclosure. Use when creating a new skill, refactoring or auditing an existing skill, troubleshooting skill triggering or adherence, or deciding between a skill and another agent mechanism such as project rules or lifecycle hooks.
---

# Skill Authoring

Treat a skill as a versioned software artifact. Its YAML frontmatter (`name` and `description`) is the public interface matched probabilistically at runtime, while the `SKILL.md` body and bundled resources are the implementation loaded on demand. Because no compiler verifies skill selection or adherence, crisp interfaces and behavioral evaluations carry the weight of a type system. Keep `SKILL.md` under 500 lines and spend tokens only on domain rules, procedures, and routing the agent does not already know.

## Confirm a skill is the right mechanism

Before writing a skill, classify the requirement by **who invokes it** and **how strong the guarantee must be**:

| Need | Invoker | Guarantee | Right mechanism |
| :--- | :--- | :--- | :--- |
| Judgment-dependent domain workflow or procedure | Model (or user) | Advisory | **Skill** |
| Short repo-wide guidance needed in every session | Runtime (always loaded) | Advisory | **Project rules / memory file** (e.g., `AGENTS.md`) |
| Action that must run only on explicit user choice | User | Deterministic invocation | **Explicit user command / saved prompt** |
| Unconditional invariant, formatter, or blocking safety gate | Runtime lifecycle event | Deterministic / blocking | **Lifecycle hook** |
| External API, database, or live service access | Model via tool call | Capability binding | **External tool / MCP** |
| Context isolation or parallel delegation | Model | Task scoping | **Subagent** |

Never rely on advisory prose in a skill when a rule must hold on every tool call or commit; enforce unconditional invariants in lifecycle hooks. For full architectural details and third-party trust rules, read [references/architecture-and-mechanisms.md](references/architecture-and-mechanisms.md).

## Choose a workflow

- **Creating a new skill** -> Follow **Creation workflow** below.
- **Revising, refactoring, or debugging an existing skill** -> Follow **Revision workflow** below.
- **Adopting or editing a third-party skill** -> Read the third-party trust audit in [references/architecture-and-mechanisms.md](references/architecture-and-mechanisms.md) before reading, running, or modifying external resources.

## Creation workflow

Copy this checklist and track progress as you build:

```text
Skill Creation Progress:
- [ ] Step 1: Confirm mechanism fit, single responsibility, and low coupling
- [ ] Step 2: Run baseline tasks and author >= 3 evaluation cases
- [ ] Step 3: Design frontmatter interface and 3-level staged layout
- [ ] Step 4: Draft minimal instructions calibrated to task fragility
- [ ] Step 5: Run validation feedback loop and script unit tests
- [ ] Step 6: Verify in fresh sessions across target model tiers
```

1. **Scope the unit**: Confirm the task belongs in a skill, holds one coherent capability (single responsibility), and avoids hidden coupling to another skill's internal format or shared files.
2. **Build evaluations first**: Run representative tasks without a skill, record concrete failures or missing context, and turn them into at least 3 evaluation cases covering should-trigger, should-not-trigger, and expected-behavior rubrics. Read [references/evaluation-and-revision.md](references/evaluation-and-revision.md) for the evaluation schema and two-instance development loop.
3. **Design the interface and staged layout**:
   - Choose `name` matching the parent directory (1–64 chars, lowercase letters, digits, single hyphens; prefer gerund or consistent noun phrases; avoid vague names such as `helper` or `utils`).
   - Write `description` in strict third person (<= 1,024 chars, no XML tags) stating **what** the skill does, **when** to use it, concrete trigger keywords, and scope boundaries.
   - Plan 3-level progressive disclosure: metadata (`name` + `description` always in context), `SKILL.md` body (< 500 lines / ~5,000 tokens loaded on activation), and on-demand `references/`, `scripts/`, or `assets/` linked one level deep from `SKILL.md`.
4. **Draft minimal instructions**: Omit general coding or domain knowledge the agent already holds. Calibrate degrees of freedom to fragility: heuristics for high freedom, parameterized templates for medium freedom, and exact commands or scripts for low freedom. Pick one default with named escape hatches, lock consistent terminology, use forward slashes only, and avoid date-gated prose. Read [references/patterns-and-scripts.md](references/patterns-and-scripts.md) for layout patterns, templates, plan-validate-execute, and script rules.
5. **Validate and iterate**: Run the deterministic validator:
   ```bash
   python3 scripts/validate_skill.py <skill-dir> --strict
   ```
   Fix every reported error and applicable warning, re-run until exit code is `0`, and run unit tests for any bundled scripts before proceeding.
6. **Evaluate across clean sessions**: Test with a fresh evaluation instance that has only the skill loaded, measure pass rates over multiple trials, observe file navigation, verify across fast, balanced, and high-reasoning model tiers, and complete [references/review-checklist.md](references/review-checklist.md).

## Revision workflow

Copy this checklist when updating or debugging an existing skill:

```text
Skill Revision Progress:
- [ ] Step 1: Collect concrete failure observations from real runs
- [ ] Step 2: Diagnose root cause using the triage table below
- [ ] Step 3: Refactor interface, routing, references, or scripts
- [ ] Step 4: Validate structure and run script unit tests
- [ ] Step 5: Re-test in a fresh session against regression cases
```

| Observed symptom | Likely root cause and fix |
| :--- | :--- |
| Missed trigger or false positive | Refine `name` and third-person `description` with concrete task terms and exclusions; split multi-purpose skills. |
| Unexpected read order or missed reference | Replace nested chains with direct one-level links in `SKILL.md` paired with explicit conditional triggers ("Read `references/X.md` when..."). |
| Repeated re-reads of the same reference | Promote the frequently accessed core rules directly into `SKILL.md`. |
| Bundled file never accessed | Signal when to read it from `SKILL.md` or remove dead content. |
| Bloated `SKILL.md` (> 500 lines) | Strip general background; move domain schemas or advanced branches into `references/` with a top table of contents on files over 100 lines. |
| Rule repeatedly ignored or skipped | Increase prominence ("MUST"), add a script-backed validation loop, or move unconditional invariants into a lifecycle hook. |

Read [references/evaluation-and-revision.md](references/evaluation-and-revision.md) for structured root-cause analysis and iterative refinement.

## Core authoring rules

- **Frontmatter limits**: `name` <= 64 chars (`^[a-z0-9]+(-[a-z0-9]+)*$`, matches folder name, no XML tags); `description` <= 1,024 chars, non-empty, third person, no XML tags; optional `compatibility` <= 500 chars.
- **One-level references and TOCs**: Link every reference directly from `SKILL.md` (never chain `a.md` -> `b.md`), and place a `## Contents` table of contents near the top of any reference file exceeding 100 lines.
- **Portable paths and timeless prose**: Always use forward slashes (`scripts/tool.py`), use one canonical term per concept, and place deprecated legacy behavior in a separate `## Legacy patterns` section rather than date-conditional prose.
- **Script discipline**: State unambiguously whether to **run** a script (output only enters context) or **read** it as reference. Handle expected errors explicitly with actionable messages, avoid unexplained magic constants, declare all package/CLI dependencies, and cover scripts with deterministic unit tests.

## Bundled references and scripts

- [references/architecture-and-mechanisms.md](references/architecture-and-mechanisms.md) — Read when deciding between skills, rules, commands, hooks, MCP, or subagents, or when auditing a third-party skill.
- [references/patterns-and-scripts.md](references/patterns-and-scripts.md) — Read when designing naming/descriptions, multi-domain layouts, output templates, feedback loops, plan-validate-execute, or bundled scripts and MCP references.
- [references/evaluation-and-revision.md](references/evaluation-and-revision.md) — Read when building baseline evaluations, running the two-instance authoring/testing loop, or troubleshooting navigation and triggering issues.
- [references/review-checklist.md](references/review-checklist.md) — Read before finalizing a new skill or signing off on a revision.

**Validation utility**: Requires Python 3.9+ standard library only (no external packages). Run `python3 scripts/validate_skill.py <skill-dir>` (supports `--json`, `--strict`, and `--allow-name-mismatch`) to validate frontmatter, line/token budgets, forward-slash paths, link resolution, one-level reference depth, TOC presence on long references, orphan files, and timeless prose.
