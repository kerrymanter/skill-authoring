# Evaluation-Driven Authoring and Revision

## Contents
- [Evaluation-driven authoring](#evaluation-driven-authoring)
- [Two-instance authoring and testing loop](#two-instance-authoring-and-testing-loop)
- [Diagnosing navigation and compliance failures](#diagnosing-navigation-and-compliance-failures)
- [Cross-model and team validation](#cross-model-and-team-validation)

## Evaluation-driven authoring

Author evaluations before writing extensive skill documentation. Building tests from observed failures prevents documenting imagined problems that never occur in real tasks.

1. **Identify gaps from baseline runs**: Execute representative tasks without any skill loaded and record where the agent fails, guesses wrong conventions, or repeatedly asks for context.
2. **Author at least three evaluation cases**: Cover normal execution, boundary cases, and negative triggers (tasks that look related but should not activate the skill).
3. **Measure the baseline**: Record baseline pass rates without the skill.
4. **Write minimal instructions**: Draft only the frontmatter, routing, references, and scripts required to close the measured gaps.
5. **Run multi-trial evaluations**: Because model outputs are probabilistic, run each case multiple times and evaluate against a clear rubric rather than relying on a single pass or exact string equality.

Example evaluation case structure:

```json
{
  "skills": ["pdf-processing"],
  "query": "Extract all text from this PDF file and save it to output.txt",
  "should_trigger": true,
  "files": ["test-files/document.pdf"],
  "expected_behavior": [
    "Reads the PDF using the specified extraction library or script",
    "Extracts text from every page without omissions",
    "Writes readable output to output.txt"
  ]
}
```

Include `should_trigger: false` cases (near-miss prompts from adjacent domains) to verify the `description` does not cause false activations.

## Two-instance authoring and testing loop

Separating design from verification catches blind spots caused by shared session history:

1. **Complete a task organically**: Solve a real task interactively with an **authoring instance**, noting every convention, file location, and edge rule you had to supply manually.
2. **Synthesize the skill**: Ask the authoring instance to capture the reusable workflow, then prune explanations of general knowledge the model already knows.
3. **Test in a clean context**: Open a **fresh evaluation instance** that has only the candidate skill available (none of the authoring conversation history) and assign real tasks.
4. **Feed back exact observations**: Record where the fresh instance failed to trigger, misread references, or skipped a constraint, then return to the authoring instance with those concrete observations to refine structure and wording.

## Diagnosing navigation and compliance failures

| Observation in fresh runs | Diagnosis | Remediation |
| :--- | :--- | :--- |
| Skill does not activate on expected prompts | Interface (`name` / `description`) lacks matching domain nouns/verbs or is written in first/second person | Rewrite `description` in third person with concrete actions, file types, and "Use when..." trigger contexts |
| Skill activates on unrelated prompts | Scope is too broad or multiple capabilities are bundled together | Narrow scope to one capability, split multi-purpose skills, and state explicit exclusions in `description` |
| Agent reads files in a confusing order | Routing pointers in `SKILL.md` lack clear conditional triggers | Add explicit "Read `references/X.md` when..." cues next to each one-level link |
| Agent opens a reference file and misses rules halfway down | Nested link chain triggered a partial read, or long reference lacks orientation | Flatten all links to one level from `SKILL.md` and add a `## Contents` TOC on references over 100 lines |
| Agent reloads the same reference on every task | Core workflow facts were pushed out of `SKILL.md` | Promote high-frequency core rules back into `SKILL.md` |
| Bundled file is never opened | Content is redundant or never signposted in `SKILL.md` | Delete unused material or add an explicit workflow step pointing to it |
| Agent skips a mandatory constraint | Prose phrasing is buried or too weak, or rule belongs outside a skill | Elevate visibility ("MUST"), pair with a validation script loop, or enforce via a runtime lifecycle hook |

## Cross-model and team validation

Skills amplify or constrain the underlying model, so test across every model tier intended for production use:

- **Fast, economical tier**: Verify instructions provide sufficient explicit steps and concrete examples without relying on unspoken leaps.
- **Balanced tier**: Verify workflow clarity, routing precision, and token efficiency.
- **High-reasoning tier**: Verify `SKILL.md` stays crisp without patronizing or over-explaining fundamentals.

When sharing skills with a team, collect real-session feedback on three questions: whether the skill triggers at the right moment, whether every step is unambiguous without verbal clarification, and which recurring edge cases remain uncovered.
