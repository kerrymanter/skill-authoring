---
name: skill-authoring
description: Authors, structures, validates, evaluates, and revises Agent Skills (SKILL.md, bundled references, and utility scripts) using software-engineering principles and progressive disclosure. Use when creating a new skill, refactoring or auditing an existing or third-party skill, troubleshooting skill triggering or adherence, or deciding between a skill and another agent mechanism such as project rules files or lifecycle hooks. Do not use for application code or CI pipelines unrelated to Agent Skills.
---

# Skill Authoring

Treat a skill as a versioned software artifact. Its YAML frontmatter (`name` and `description`) is the public interface matched probabilistically at runtime, while the `SKILL.md` body and bundled resources form the implementation loaded on demand. Because no compiler verifies selection or adherence, crisp interfaces and behavioral evaluations carry the weight of a type system. Keep `SKILL.md` under 500 lines and include only domain rules, procedures, and routing the agent lacks.

## Confirm mechanism fit

- **Skill**: Judgment-dependent workflow, domain procedure, or reusable template loaded on demand.
- **Project rules file** (e.g., `AGENTS.md`): Brief repo-wide conventions loaded every session (still advisory).
- **Explicit user command**: User-triggered workflow or prompt that must run only when invoked by name.
- **Lifecycle hook**: Unconditional invariant, formatter, or blocking safety gate enforced by the runtime (never rely on advisory skill prose for hard guarantees).

Read [references/architecture-and-mechanisms.md](references/architecture-and-mechanisms.md) for the full mechanism decision matrix, command-to-skill continuum, pre-tool vs. post-tool hook boundary, and third-party trust audit.

## Choose a workflow

- **Creating a new skill** -> Follow **Creation workflow** below.
- **Revising, refactoring, or auditing an existing skill** -> Follow **Revision workflow** below.
- **Deciding between a skill and another agent mechanism** -> Check **Confirm mechanism fit** above and read [references/architecture-and-mechanisms.md](references/architecture-and-mechanisms.md).
- **Adopting or editing a third-party skill** -> Complete the third-party trust audit in [references/architecture-and-mechanisms.md](references/architecture-and-mechanisms.md) before installing, running, or modifying external files; if adopting afterward, continue to **Revision workflow** and [references/review-checklist.md](references/review-checklist.md).

## Creation workflow

Copy this checklist and track progress as you build:

```text
Skill Creation Progress:
- [ ] Step 1: Confirm mechanism fit, single responsibility, and low coupling
- [ ] Step 2: Run baseline tasks and author >= 3 evaluation cases
- [ ] Step 3: Design frontmatter interface and three-level staged layout
- [ ] Step 4: Draft minimal instructions calibrated to task fragility
- [ ] Step 5: Run structural validation and bundled script unit tests
- [ ] Step 6: Evaluate in fresh instances across target model tiers
```

1. **Scope the unit**: Confirm the capability fits a skill, serves one coherent responsibility, and maintains low coupling by declaring external tools or called skills explicitly.
2. **Author evaluation cases first**: Run representative tasks without a skill, document concrete gaps, and create at least 3 evaluation cases covering positive triggers, negative triggers, and expected-behavior rubrics. Read [references/evaluation-and-revision.md](references/evaluation-and-revision.md) for the evaluation case schema and two-instance authoring loop.
3. **Design the interface and staged layout**:
   - `name`: 1–64 chars, `^[a-z0-9]+(-[a-z0-9]+)*$`, matches the parent directory, contains no XML tags, aligns with the library-wide naming convention (prefer gerund or consistent noun phrases; avoid vague names such as `helper` or `utils`).
   - `description`: non-empty, <= 1,024 chars, strict third person, contains no XML tags; states what the skill does, when to use it, concrete trigger keywords, and scope exclusions. Optional `compatibility` <= 500 chars.
   - Three-level progressive disclosure: metadata (`name` + `description` always resident), `SKILL.md` body (< 500 lines / ~5,000 tokens loaded on activation), and bundled files linked directly from `SKILL.md` one level deep, with a table of contents near the top of any reference file exceeding 100 lines.
4. **Draft minimal instructions**: Calibrate degrees of freedom to task fragility, recommend one default with named escape hatches, use consistent terminology, use forward-slash paths only, and keep prose timeless (isolate deprecated workflows under `## Legacy patterns` or a collapsed `<details>` block). Read [references/patterns-and-scripts.md](references/patterns-and-scripts.md) for layout patterns, workflow templates, worked examples, and utility script rules.
5. **Validate and iterate**: Run the bundled utility script from the skill root or via its full path (`<skill-authoring-dir>`):
   ```bash
   python3 <skill-authoring-dir>/scripts/validate_skill.py <skill-dir>
   ```
   Fix every reported error before proceeding, inspect any warnings and resolve applicable issues (add `--strict` in CI to fail on warnings), and run deterministic unit tests for all bundled scripts.
6. **Verify across clean sessions**: Test with a fresh evaluation instance that has only the skill loaded across fast, balanced, and high-reasoning model tiers, refine from observed behavior, and complete [references/review-checklist.md](references/review-checklist.md).

## Revision workflow

Copy this checklist when updating or debugging an existing skill:

```text
Skill Revision Progress:
- [ ] Step 1: Collect concrete failure observations from real runs
- [ ] Step 2: Diagnose root cause via the symptom triage table
- [ ] Step 3: Refactor frontmatter, routing, reference files, or bundled scripts
- [ ] Step 4: Run structural validation and bundled script unit tests
- [ ] Step 5: Re-test in a fresh evaluation instance against regression cases
```

Use the symptom-to-remediation table and existing-skill iteration loop in [references/evaluation-and-revision.md](references/evaluation-and-revision.md) to diagnose triggering, navigation, or compliance failures. When refactoring layout or scripts, follow [references/patterns-and-scripts.md](references/patterns-and-scripts.md), re-run `scripts/validate_skill.py`, and sign off against [references/review-checklist.md](references/review-checklist.md).

## Bundled references and utility script

- [references/architecture-and-mechanisms.md](references/architecture-and-mechanisms.md) — Read when choosing among skills, project rules files, explicit user commands, lifecycle hooks, external tools, or subagents, or when auditing third-party skills.
- [references/patterns-and-scripts.md](references/patterns-and-scripts.md) — Read when designing naming, descriptions, progressive disclosure layouts, degrees of freedom, instruction patterns, templates, or bundled scripts.
- [references/evaluation-and-revision.md](references/evaluation-and-revision.md) — Read when building evaluation cases, running the two-instance authoring or revision loop, or diagnosing triggering and navigation failures.
- [references/review-checklist.md](references/review-checklist.md) — Read before finalizing a new skill or signing off on a revision.

**Bundled utility script** (`scripts/validate_skill.py`, Python 3.9+ standard library only):
Run `python3 <skill-authoring-dir>/scripts/validate_skill.py <skill-dir> [--json] [--strict] [--allow-name-mismatch]`. Use `--strict` to treat warnings as failures and `--allow-name-mismatch` when validating staged directories whose folder name differs from `name`.
Exit codes: `0` pass, `1` validation failure, `2` missing or unreadable directory. With `--json`, stdout emits `{"status": "pass", "skill_dir": "...", "skill_name": "...", "metrics": {"body_lines": 0, "body_approx_tokens": 0, "direct_references": 0, "bundled_scripts": 0, "error_count": 0, "warning_count": 0}, "errors": [], "warnings": []}`.
