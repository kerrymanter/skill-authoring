# Skill Authoring Review Checklist

Verify every item below before committing a new skill or signing off on a revision.

## Mechanism and scope

- [ ] A skill is the right mechanism (judgment-dependent workflow rather than an unconditional invariant better suited for a lifecycle hook or a short repo-wide rule).
- [ ] The skill holds one cohesive capability with low coupling to other skills.

## Frontmatter and structure

- [ ] `name` is 1–64 chars, lowercase alphanumeric + single hyphens only, has no XML tags, and matches the parent directory name.
- [ ] `name` uses a clear, consistent naming style (such as gerund form) and avoids vague names (`helper`, `utils`, `tools`).
- [ ] `description` is non-empty, <= 1,024 chars, free of XML tags, written in strict third person, and states both **what** the skill does and **when** to use it with concrete trigger keywords.
- [ ] `SKILL.md` body stays under 500 lines (~5,000 tokens) and omits general knowledge the agent already possesses.
- [ ] Every bundled reference file is linked directly from `SKILL.md` (one level deep, zero nested file chains).
- [ ] Every reference file longer than 100 lines begins with a `## Contents` table of contents.
- [ ] All bundled reference files are actively referenced by `SKILL.md` (no orphan files).

## Instruction quality

- [ ] Instruction specificity matches task fragility (degrees of freedom calibrated appropriately).
- [ ] One clear default is recommended with named escape hatches rather than an overwhelming menu of options.
- [ ] Terminology is consistent throughout (one canonical term per concept).
- [ ] Complex workflows include ordered steps and a copyable progress checklist where helpful.
- [ ] Output format or style requirements include concrete templates or input/output examples.
- [ ] All file paths use forward slashes (`/`), with zero backslash separators.
- [ ] No time-sensitive date-gated prose appears in the main flow; deprecated patterns sit in a clearly marked legacy section.

## Bundled scripts and external tools

- [ ] Instructions clearly distinguish **run** (execute script; output only enters context) from **read** (inspect script logic).
- [ ] Scripts handle predictable errors explicitly with actionable messages instead of crashing or deferring recovery.
- [ ] Script constants and thresholds are clearly named and documented in skill docs (no unexplained magic numbers).
- [ ] All required runtimes, packages, and CLI tools are stated explicitly without assuming availability.
- [ ] External MCP tools include fully qualified server and tool names per host convention.
- [ ] Non-trivial bundled scripts have deterministic unit tests and pass cleanly.
- [ ] Quality-critical workflows enforce a validation feedback loop (validate -> fix -> re-validate).

## Evaluation and trust

- [ ] At least three evaluation cases exist (including positive and negative trigger queries and expected-behavior rubrics).
- [ ] Tested in a fresh evaluation session across all target model tiers and refined against real observations.
- [ ] Any third-party sources, scripts, or external URLs have been audited line by line against the skill's stated scope.
