# Patterns, Layouts, and Bundled Scripts

## Contents
- [Naming and description guidelines](#naming-and-description-guidelines)
- [Progressive disclosure layouts](#progressive-disclosure-layouts)
- [Degrees of freedom](#degrees-of-freedom)
- [Workflow and instruction patterns](#workflow-and-instruction-patterns)
- [Bundled utility scripts and external tools](#bundled-utility-scripts-and-external-tools)

## Naming and description guidelines

### Skill name rules

- Length: 1–64 characters.
- Allowed characters: lowercase letters (`a-z`), digits (`0-9`), and single hyphens (`-`). Never start or end with a hyphen, never use consecutive hyphens (`--`), and never include XML tags.
- Directory parity: `name` MUST match the parent directory name.
- Library-wide consistency: Keep one naming convention across your entire skill library—prefer gerund form (`processing-pdfs`, `testing-code`, `analyzing-spreadsheets`) or consistent noun/verb phrases (`pdf-processing`, `process-pdfs`). Avoid vague names (`helper`, `utils`, `tools`, `data`, `files`, `documents`).

### Description and compatibility fields

The `description` field is the sole trigger metadata always visible at startup:

- Required, non-empty, maximum 1,024 characters, and free of XML tags.
- **Write strictly in third person**: The skill catalog is injected into the model's system context; first-person (`I can...`) or second-person (`You can...`) phrasing degrades matching.
- **State function and triggers**: Include what the skill does, concrete situations and keywords indicating when to use it, and exclusions when adjacent tasks might falsely trigger.
- **Optional `compatibility` field**: String of up to 500 characters specifying required runtimes, system packages, or network access (for example, `compatibility: Requires Python 3.10+ and git; offline safe`).

```yaml
---
name: spreadsheet-analysis
description: Analyzes Excel spreadsheets, builds pivot tables, and generates summary charts. Use when working with .xlsx workbooks, tabular financial exports, or multi-sheet data aggregation. Do not use for plain CSV text formatting.
---
```

Weak descriptions to avoid:

```yaml
description: Helps with documents.
```

```yaml
description: I can help you process spreadsheet data when needed.
```

## Progressive disclosure layouts

Keep `SKILL.md` under 500 lines (~5,000 tokens) and link specialized files directly from `SKILL.md`:

- **High-level guide with focused references**: Place quick-start steps in `SKILL.md` and link `references/api.md`, `references/forms.md`, and `references/examples.md` with clear triggers for when to read each.
- **Domain-specific split**: For multi-domain skills, place schemas in `references/finance.md`, `references/sales.md`, and `references/product.md` so asking about one domain never loads unrelated schemas. For very large reference files, show a targeted search command so the agent queries specific terms without loading the full file:

```bash
grep -i "revenue" references/finance.md
```

- **Conditional branches**: Keep common workflows in `SKILL.md` and link specialized branches (such as redlining or low-level serialization) to dedicated reference files.

Structural constraints for all bundled files:

- **One level deep from `SKILL.md`**: Never chain reference files (`a.md` linking to `b.md`), because agents often issue partial reads on nested files and act on incomplete context.
- **Table of contents for long references**: Any reference file longer than 100 lines MUST start with a table of contents near the top (such as `## Contents`) so partial previews still show full scope.
- **Static templates and assets**: Store output templates, schemas, or images under `assets/` only when needed as raw materials rather than Markdown prose; link optional assets directly from `SKILL.md` when used across workflows.
- **No upfront token penalty for unread files**: Bundling comprehensive docs, schemas, or reference datasets incurs zero context cost until read, so keep reference files complete rather than truncating useful detail.
- **Descriptive filenames and forward slashes**: Name files by topic (`references/form-validation.md`, not `docs/doc2.md`). Always use forward-slash paths (`scripts/check.py`); never use backslash path separators.

## Degrees of freedom

Calibrate instruction specificity to task fragility:

**High freedom (text heuristics)** when multiple valid approaches depend on context:

```markdown
## Code review process

1. Analyze structure and module boundaries.
2. Check for potential bugs, edge cases, and error handling gaps.
3. Suggest concrete improvements for readability and maintainability.
```

**Medium freedom (parameterized template or signature)** when a preferred pattern exists with configurable options:

```python
def generate_report(data, output_format="markdown", include_charts=True):
    summary = summarize_metrics(data)
    return render_report(summary, output_format=output_format, charts=include_charts)
```

**Low freedom (locked command or utility script)** when execution order is fragile or error-prone:

```markdown
## Database migration

Run this exact command without altering flags:

`python3 scripts/migrate.py --verify --backup`
```

## Workflow and instruction patterns

- **Conditional workflow pattern**: Route decision points explicitly in `SKILL.md`, pushing large branch procedures into separate reference files:

```markdown
## Document modification workflow

1. Determine the task type:
   - Creating a new document -> Read references/creation.md
   - Editing an existing document -> Unpack archive, edit XML, validate, and repack
```

- **Copyable checklist workflow pattern**: For multi-step operations (with or without code), provide a Markdown checklist the agent can copy into its working response and check off sequentially:

```text
Research Synthesis Progress:
- [ ] Step 1: Read source documents
- [ ] Step 2: Identify recurring themes
- [ ] Step 3: Cross-reference every claim against sources
- [ ] Step 4: Draft summary and verify citations
```

- **Provide defaults, not menus**: Recommend one default approach and name the exact escape hatch rather than offering an unranked list of alternatives:

```markdown
Good: Use `pdfplumber` for text extraction; use `pdf2image` with OCR only for scanned pages.
Bad: You can use `pypdf`, `pdfplumber`, `PyMuPDF`, or `pdf2image`...
```

- **Use consistent terminology**: Pick one canonical term per concept (`API endpoint`, `field`, `extract`) and avoid rotating synonyms.
- **Keep prose timeless**: Never write instructions gated on calendar cutoffs ("Prior to YYYY-MM do X; afterward do Y"). Isolate deprecated behavior inside a clearly labeled `## Legacy patterns` section or collapsed `<details>` block.
- **Output templates**: State explicitly whether formatting is mandatory (`ALWAYS use this exact layout`) or flexible (`Adapt sections as findings warrant`).

```markdown
## Report structure

ALWAYS use this exact layout:

## Executive summary
[One-paragraph summary]

## Key findings
- [Finding with supporting data]
```

- **Worked input/output examples**: For tone, commit messages, or structured style rules, supply 2–3 concrete input/output pairs:

```text
Input: Fixed bug where invoice dates shifted across timezones
Output:
fix(billing): normalize invoice dates to UTC timestamps
```

- **Validation feedback loops**: Require `edit -> run validator -> inspect errors -> fix -> re-validate -> proceed only on pass`. Pair with either a utility script or an explicit style-guide checklist.
- **Plan-validate-execute**: For batch or destructive edits, enforce `analyze -> write changes.json -> run scripts/validate_plan.py changes.json -> execute -> verify`. Ensure the validator emits specific actionable errors naming invalid keys alongside valid options.
- **Visual analysis**: When forms or layouts can be rendered to images, bundle a rendering script and instruct the agent to inspect rendered images visually.

## Bundled utility scripts and external tools

- **Prefer deterministic scripts over ad-hoc generation**: Bundled scripts improve reliability, keep source code out of context, and ensure repeatable outputs.
- **Document arguments and output format in `SKILL.md`**: Specify exact invocation flags and expected stdout structure so agents can run scripts without reading their implementation:

```bash
python3 scripts/analyze_form.py input.pdf > fields.json
```

Expected stdout structure:

```json
{
  "field_name": {"type": "text", "x": 100, "y": 200}
}
```

- **Separate run intent from read intent**: Say "Run `scripts/analyze.py` to extract fields" when executing, and "Read `scripts/analyze.py` for extraction rules" only when reading source is required.
- **Solve, don't defer**: Catch predictable errors explicitly inside scripts and emit clear diagnostics or fallback behavior rather than crashing and leaving recovery to the agent:

```python
def read_or_initialize(path):
    try:
        with open(path, encoding="utf-8") as handle:
            return handle.read()
    except FileNotFoundError:
        with open(path, "w", encoding="utf-8") as handle:
            handle.write("")
        return ""
```

- **Avoid unexplained magic constants**: Name constants descriptively and document parameter rationale in prose or reference docs rather than leaving opaque values.
- **Declare dependencies explicitly**: State required runtimes, packages, and CLI binaries in `SKILL.md` (and `compatibility` when relevant). Account for sandboxed or offline environments without package installation access.
- **Disambiguate external MCP tools**: Qualify external Model Context Protocol tool references with both the server identifier and tool name using the host runtime's convention so multiple servers never collide.
- **Test scripts deterministically**: Maintain unit tests for bundled utility scripts and run them whenever scripts or instructions change.
