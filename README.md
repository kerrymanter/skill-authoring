# skill-authoring

A portable Agent Skill for authoring, structuring, validating, evaluating, and revising Agent Skills in accordance with the open Agent Skills specification and software-engineering principles.

## Repository Structure

```text
skill-authoring/
├── .gitignore
├── README.md
├── SKILL.md
├── evals/
│   └── evals.json
├── references/
│   ├── architecture-and-mechanisms.md
│   ├── evaluation-and-revision.md
│   ├── patterns-and-scripts.md
│   └── review-checklist.md
├── scripts/
│   └── validate_skill.py
└── tests/
    └── test_validate_skill.py
```

## Validation Script Usage

Requires Python 3.9 or later using standard library modules only.

```bash
python3 scripts/validate_skill.py <skill-dir> [--json] [--strict] [--allow-name-mismatch]
```

Options:

- `--json`: Emit a structured JSON report containing `status`, `skill_dir`, `skill_name`, `metrics`, `errors`, and `warnings`.
- `--strict`: Treat warnings as validation failures (exit code `1`).
- `--allow-name-mismatch`: Allow the frontmatter `name` field to differ from the parent directory name (for temporary staging directories).

Exit codes: `0` on pass, `1` on validation failure, `2` when `<skill-dir>` is missing or unreadable.

### Language Coverage and Validator Thresholds

Structural checks apply across all languages (frontmatter fields and limits, line and CJK-aware token budgets, forward-slash paths, link resolution, one-level reference depth, tables of contents on long references in English, Chinese, or Japanese, and orphan file detection across `references/`, `reference/`, and non-standard root Markdown files). Prose-specific warnings (first/second-person pronouns in `description` and time-sensitive calendar dates outside a legacy section) automatically run only when the analyzed prose is primarily Latin text, avoiding false positives on Chinese or Japanese skills.

Thresholds in [`validate_skill.py`](scripts/validate_skill.py):

- `MAX_NAME_LENGTH = 64`: Maximum character length allowed for the frontmatter `name` field.
- `MAX_DESCRIPTION_LENGTH = 1024`: Maximum character length allowed for the frontmatter `description` field.
- `MAX_COMPATIBILITY_LENGTH = 500`: Maximum character length allowed for the optional `compatibility` field.
- `MAX_BODY_LINES = 500` and `MAX_BODY_APPROX_TOKENS = 5000` (with `CHARS_PER_APPROX_TOKEN = 4` for Latin/other characters and `1` token per CJK character): Recommended upper bounds for the `SKILL.md` body once activated.
- `REFERENCE_TOC_LINE_THRESHOLD = 100`, `TOC_SCAN_LINE_LIMIT = 40`, and `MIN_TOC_BULLET_COUNT = 3`: Reference files longer than 100 lines should place a table of contents heading or at least three anchor-linked bullets within the first 40 lines so partial reads still show full scope.
- `LATIN_TO_CJK_HEURISTIC_RATIO = 5`: Prose is treated as primarily Latin only when ASCII letters appear and either zero CJK characters are present or ASCII letters outnumber CJK characters by at least 5:1, preventing English-only prose warnings from firing on CJK skills that include inline technical terms.

## Behavioral Evaluations and Unit Tests

- Behavioral evaluation suite: [`evals/evals.json`](evals/evals.json) defines positive trigger, mechanism-selection, trust-audit, and negative trigger cases for fresh-session evaluation runs.
- Deterministic script tests (no bytecode cache written):

```bash
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests -v
```

## Sources

This skill synthesizes and adapts guidance from the following upstream works for maintainer reference:

- [Skill authoring best practices](https://platform.claude.com/docs/en/agents-and-tools/agent-skills/best-practices.md)
- Giuseppe Destefanis, [Authoring Agent Skills: A Software-Engineering Approach](https://doi.org/10.48550/arXiv.2607.25032)

Vendor-specific extensions and product-specific rules from these sources are intentionally omitted from `SKILL.md` and `references/` so the skill remains portable under the open Agent Skills specification ([agentskills.io](https://agentskills.io)).