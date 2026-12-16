# Evaluation-Driven Authoring and Revision

## Evaluation-driven authoring

Author evaluation cases before writing extensive skill documentation. Building tests from observed failures prevents documenting imagined edge cases that never arise in real work.

1. **Identify gaps from baseline runs**: Execute representative tasks without any skill loaded and log where the agent fails, guesses wrong conventions, or repeatedly asks for missing facts.
2. **Author at least three evaluation cases**: Cover normal execution, edge cases, and negative triggers (adjacent prompts that must not activate the skill).
3. **Record the baseline**: Measure pass rates without the skill. Most agent runtimes do not include a built-in skill evaluation runner, so maintain a structured `evals/evals.json` suite or lightweight test harness to score multi-trial results.
4. **Write minimal instructions**: Draft only the frontmatter, routing, reference files, and utility scripts required to close measured gaps.
5. **Evaluate across multiple runs**: Because model selection and generation are probabilistic, run each evaluation case multiple times and judge pass rates against explicit behavior rubrics rather than single-run string equality.

Example `evals/evals.json` array structure (`id` and `files` are optional; `skills`, `query`, `should_trigger`, and `expected_behavior` are core fields):

```json
[
  {
    "id": "extract-pdf-text",
    "skills": ["pdf-processing"],
    "query": "Extract all text from this PDF file and save it to output.txt",
    "should_trigger": true,
    "files": ["test-files/document.pdf"],
    "expected_behavior": [
      "Reads the PDF using the specified extraction library or utility script",
      "Extracts text from every page without omissions",
      "Writes readable output to output.txt"
    ]
  }
]
```

Include `should_trigger: false` cases (near-miss prompts from adjacent domains) to verify the `description` avoids false activations.

## Two-instance authoring and testing loop

Separating design context from execution context exposes hidden assumptions:

### Creating a new skill

1. **Complete a task organically and capture evals**: Solve a real task with an **authoring instance**, noting every convention, file location, and rule supplied manually, and turn observed gaps into at least three evaluation cases.
2. **Synthesize the skill**: Ask the authoring instance to capture the reusable workflow, strip explanations of general knowledge the model already holds, and split large schemas into `references/`.
3. **Test in a clean session**: Open a **fresh evaluation instance** with only the candidate skill loaded (zero authoring conversation history) and run real tasks.
4. **Refine from observations**: Return concrete failure notes to the authoring instance and tighten structure, routing, or examples.

### Iterating on an existing skill

1. **Run real workflows**: Exercise the installed skill with a **fresh evaluation instance** on actual production prompts rather than synthetic toy inputs.
2. **Record exact misses**: Note where a constraint was skipped, a reference file was missed, or triggering misfired.
3. **Diagnose with the authoring instance**: Share current `SKILL.md` and observed failures; elevate buried rules ("MUST"), attach a validator feedback loop, or move unconditional rules into a lifecycle hook.
4. **Re-test and repeat**: Verify fixes against regression cases and continue observing real usage.

## Diagnosing navigation and compliance failures

| Observation in fresh runs | Diagnosis | Remediation |
| :--- | :--- | :--- |
| Skill misses expected prompts | Interface (`name` / `description`) lacks domain keywords or uses first/second person | Rewrite `description` in third person with concrete actions, file types, and explicit trigger situations |
| Skill activates on unrelated prompts | Scope is too broad or bundles unrelated capabilities | Scope to one responsibility, split multi-purpose skills, and state exclusions in `description` |
| `SKILL.md` exceeds 500 lines or ~5,000 tokens | General knowledge or large schemas remain in `SKILL.md` | Strip general background; split domain or advanced sections into `references/` with a TOC near the top on files > 100 lines |
| Agent reads files in an unexpected order | Routing pointers in `SKILL.md` lack clear conditional cues | Place explicit "Read `references/X.md` when..." triggers beside each one-level link |
| Agent opens a reference file and misses lower rules | Nested reference chain caused a partial read, or long file lacks orientation | Flatten links to one level from `SKILL.md` and add a table of contents near the top of references > 100 lines |
| Agent re-reads the same reference repeatedly | Core rules needed on every task were moved out of `SKILL.md` | Promote high-frequency core rules back into `SKILL.md` |
| Bundled file is never accessed | Content is unnecessary or never signposted in `SKILL.md` | Delete unused files or add an explicit workflow step pointing to them |
| Agent skips a mandatory constraint | Prose is buried/weak, or the requirement is an invariant | Emphasize ("MUST"), enforce a script-backed validation loop, or move the invariant to a lifecycle hook |

## Cross-model and team validation

Test across every model tier intended for production use:

- **Fast, economical tier**: Confirm instructions include sufficient explicit steps and concrete examples without implicit leaps.
- **Balanced tier**: Confirm workflow clarity, routing accuracy, and token economy.
- **High-reasoning tier**: Confirm `SKILL.md` stays crisp without over-explaining fundamentals.

When sharing skills across a team, gather feedback on whether the skill activates at the right time, whether steps require no verbal clarification, and which edge cases remain uncovered.
