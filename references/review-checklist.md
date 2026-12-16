# Skill Authoring Review Checklist

Verify every item below before committing a new skill or signing off on a revision.

## Mechanism and scope

- [ ] A skill is the right mechanism (judgment-dependent workflow rather than an unconditional invariant suited for a lifecycle hook or a brief project rules file).
- [ ] The skill holds one cohesive capability with low coupling; any dependencies on external tools or other skills are declared explicitly.

## Frontmatter and structure

- [ ] `name` is 1–64 chars, lowercase alphanumeric + single hyphens only, contains no XML tags, and matches the parent directory.
- [ ] `name` avoids vague words (`helper`, `utils`, `tools`) and matches the library-wide naming convention.
- [ ] `description` is non-empty, <= 1,024 chars, free of XML tags, written in strict third person, and states both what the skill does and when to use it with concrete trigger keywords.
- [ ] `SKILL.md` body stays under 500 lines (~5,000 tokens) and omits general knowledge the agent already holds.
- [ ] Every bundled reference file is linked directly from `SKILL.md` (one level deep, zero nested file chains).
- [ ] Every reference file longer than 100 lines begins with a table of contents near the top (such as `## Contents`).
- [ ] All bundled reference files are directly referenced by `SKILL.md` (no orphan files).

## Instruction quality

- [ ] Instruction specificity matches task fragility (degrees of freedom calibrated appropriately).
- [ ] One clear default is recommended with named escape hatches rather than a menu of unranked options.
- [ ] Terminology is consistent throughout (one canonical term per concept).
- [ ] Complex workflows include ordered steps, conditional branches, or a copyable checklist where helpful.
- [ ] Format- or style-sensitive tasks include concrete templates or worked input/output examples.
- [ ] All file paths use forward slashes (`/`), with zero backslash separators.
- [ ] Prose is timeless; deprecated patterns reside in a clearly labeled legacy section.

## Bundled utility scripts and external tools

- [ ] Instructions distinguish **run** (execute script; stdout only enters context) from **read** (inspect source).
- [ ] Invocation arguments and expected output formats are documented in `SKILL.md`.
- [ ] Scripts handle predictable errors explicitly with actionable messages instead of deferring failure recovery.
- [ ] Script constants and thresholds are clearly named and documented in skill docs (no unexplained magic numbers).
- [ ] Required runtimes, packages, and CLI binaries are declared explicitly without assuming installation.
- [ ] External MCP tools are qualified with server identifier and tool name per the host runtime convention.
- [ ] Bundled utility scripts have deterministic unit tests and pass cleanly.
- [ ] Quality-critical workflows enforce a validation feedback loop (validate -> fix -> re-validate).

## Evaluation and trust

- [ ] At least three evaluation cases exist (including positive triggers, negative triggers, and expected-behavior rubrics).
- [ ] Verified in fresh evaluation sessions across target model tiers and refined against real usage regressions.
- [ ] All third-party instructions, scripts, and external URLs have been audited line by line against stated scope.
