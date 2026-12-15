# skill-authoring

A portable Agent Skill for authoring, structuring, validating, evaluating, and revising Agent Skills in accordance with the open Agent Skills specification and software-engineering best practices.

## Repository Structure

```text
skill-authoring/
├── .gitignore
├── README.md
├── SKILL.md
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

### Validator Threshold Constants

All thresholds in [`validate_skill.py`](scripts/validate_skill.py) map directly to the open Agent Skills specification and progressive disclosure budgets:

- `MAX_NAME_LENGTH = 64`: Maximum character length allowed for the frontmatter `name` field.
- `MAX_DESCRIPTION_LENGTH = 1024`: Maximum character length allowed for the frontmatter `description` field.
- `MAX_COMPATIBILITY_LENGTH = 500`: Maximum character length allowed for the optional `compatibility` field.
- `MAX_BODY_LINES = 500` and `MAX_BODY_APPROX_TOKENS = 5000` (with `CHARS_PER_APPROX_TOKEN = 4` as a standard rough English text estimate): Recommended upper bounds for the `SKILL.md` body once activated.
- `REFERENCE_TOC_LINE_THRESHOLD = 100`, `TOC_SCAN_LINE_LIMIT = 40`, and `MIN_TOC_BULLET_COUNT = 3`: Reference files longer than 100 lines should place a `## Contents` heading or at least three anchor-linked bullets within the first 40 lines so partial reads still show full scope.
- `MIN_DESCRIPTION_LENGTH_HINT = 40`: Descriptions shorter than 40 characters rarely explain both capability and trigger conditions adequately.

## Running Unit Tests

Run the standard-library test suite without writing bytecode cache files:

```bash
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests -v
```