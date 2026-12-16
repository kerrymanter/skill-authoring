# Patterns, Layouts, and Bundled Scripts

## Contents
- [Naming and description guidelines](#naming-and-description-guidelines)
- [Progressive disclosure layouts](#progressive-disclosure-layouts)
- [Degrees of freedom](#degrees-of-freedom)
- [Instruction patterns](#instruction-patterns)
- [Bundled scripts and external tools](#bundled-scripts-and-external-tools)

## Naming and description guidelines

### Skill name rules

- Length: 1–64 characters.
- Allowed characters: lowercase letters (`a-z`), digits (`0-9`), and single hyphens (`-`). Never start or end with a hyphen, never use consecutive hyphens (`--`), and never include XML tags.
- Directory parity: `name` MUST match the parent directory name.
- Naming pattern: Prefer gerund form (`processing-pdfs`, `testing-code`, `authoring-skills`) or consistent noun/verb phrases (`pdf-processing`, `process-pdfs`). Avoid vague names such as `helper`, `utils`, `tools`, `data`, `files`, or `documents`.

### Description rules

The `description` field is the sole trigger metadata always visible at startup. Make every character count:

- Required, non-empty, maximum 1,024 characters, and free of XML tags.
- **Write strictly in third person**: The catalog is injected into the model's system context; first-person (`I can...`) or second-person (`You can...`) phrasing degrades matching.
- **Include both function and triggers**: State what the skill does, concrete situations/keywords indicating when to use it, and exclusions if adjacent tasks could falsely trigger.

Good example:

```yaml
---
name: spreadsheet-analysis
description: Analyzes Excel spreadsheets, builds pivot tables, and generates summary charts. Use when working with .xlsx workbooks, tabular financial exports, or multi-sheet data aggregation. Do not use for plain CSV text formatting.
---
```

Weak examples to avoid:

```yaml
description: Helps with documents.
```

```yaml
description: I can help you process spreadsheet data when needed.
```

## Progressive disclosure layouts

Keep `SKILL.md` under 500 lines (~5,000 tokens) and link specialized files directly from `SKILL.md`:

- **Pattern 1 — High-level guide with focused references**: Place quick-start instructions in `SKILL.md` and link `references/api.md`, `references/forms.md`, and `references/examples.md` with clear conditions on when to read each.
- **Pattern 2 — Domain-specific split**: For multi-domain skills, place domain schemas under `references/finance.md`, `references/sales.md`, `references/product.md` so asking about one domain never loads unrelated schemas.
- **Pattern 3 — Conditional branches**: Keep the common case inline in `SKILL.md` and point specialized branches (such as redlining or low-level serialization) to separate reference files.

Structural constraints for all bundled Markdown files:

- **One level deep from `SKILL.md`**: Never chain references (`a.md` linking to `b.md`), because agents often issue partial reads on nested files and act on incomplete context.
- **Table of contents for long references**: Any reference file longer than 100 lines MUST start with a `## Contents` section near the top so partial previews still reveal the full scope.
- **Descriptive filenames and forward slashes**: Name files by topic (`references/form-validation.md`, not `docs/doc2.md`). Always use forward-slash paths (`scripts/check.py`); never use backslash path separators.

## Degrees of freedom

Calibrate instruction specificity to task fragility and variance:

- **High freedom (text heuristics)**: Use when multiple solutions are valid and context drives the choice (e.g., code review steps).
- **Medium freedom (parameterized templates or pseudocode)**: Use when a preferred pattern exists with minor configuration differences (e.g., report generators).
- **Low freedom (exact script or locked command)**: Use when steps are fragile, destructive, or order-sensitive (e.g., database migrations). State explicitly not to alter flags or ordering.

```markdown
## Database migration

Run this exact command without modifying flags:

`python3 scripts/migrate.py --verify --backup`
```

## Instruction patterns

- **Provide defaults, not menus**: Recommend one default approach and name the exact escape hatch rather than listing five equivalent libraries.
- **Use consistent terminology**: Pick one canonical term per concept (`API endpoint`, `field`, `extract`) and avoid rotating synonyms.
- **Keep prose timeless**: Never write instructions conditioned on calendar cutoffs ("Prior to YYYY-MM do X; afterward do Y"). Isolate deprecated behavior inside a clearly labeled `## Legacy patterns` section or collapsed `<details>` block.
- **Provide output templates**: State clearly whether the template structure is mandatory ("ALWAYS use this exact layout") or adaptable.
- **Supply worked input/output examples**: For tone, commit format, or domain style, show 2–3 concrete input/output pairs instead of abstract adjectives.
- **Build validation feedback loops**: Require `edit/draft -> run validator -> inspect errors -> fix -> re-validate -> proceed only on pass`. Works equally well with a deterministic script or a style-guide checklist.
- **Use plan-validate-execute for batch or destructive operations**: Have the agent emit a structured plan file (`changes.json`), validate it with a script that reports specific invalid entries and valid alternatives, and execute changes only after validation passes.
- **Leverage visual analysis**: When inputs such as PDF forms or UI layouts can be rendered to images, bundle a rendering script and instruct the agent to inspect the resulting images visually.

## Bundled scripts and external tools

- **Bundle scripts for deterministic work**: Utility scripts save tokens, skip code generation latency, and produce consistent results across runs.
- **Separate execution intent from reading intent**: Say "Run `scripts/analyze.py` to extract fields" when executing, and "Read `scripts/analyze.py` for the extraction rules" only when the logic itself is needed.
- **Solve, don't defer**: Catch predictable errors (missing files, invalid arguments, bad inputs) inside scripts and print actionable diagnostics with valid options rather than raising raw tracebacks for the agent to guess around.
- **Avoid unexplained magic constants**: Name configuration parameters clearly and document why each threshold or constant exists so future maintainers and agents know how to tune or preserve them.
- **Declare dependencies explicitly**: State required languages, packages, and CLI binaries in `SKILL.md` (and `compatibility` frontmatter when appropriate). Account for restricted or offline execution sandboxes where runtime package installation is unavailable.
- **Disambiguate MCP tool references**: When referencing external Model Context Protocol tools, include both the server identifier and tool name according to the host runtime's naming convention (for example `ServerName:tool_name`) so multiple servers never collide.
- **Test scripts deterministically**: Bundle unit tests alongside non-trivial scripts and run them whenever instructions or scripts change.
