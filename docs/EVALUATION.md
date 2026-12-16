# Three-team beta evaluation

**Pending.** No interviews, results or adoption claims. Scope expansion
requires evidence from at least three independent teams. Use a separate
record for each team with consent and a non-identifying team label.

1. Ask for a recent duplicate-processing issue or an existing pytest fixture.
   Use a sanitized local example. Start the clock at the README. Record
   OS, Python, installation obstacles and elapsed time to the first verdict.
2. Have the developer run both examples, then diagnose an unavailable
   dedicated emulator. Ask them to explain PASS, FAIL and ERROR and locate
   the evidence in the reports. Record where they needed help.
3. Let them adapt one trusted foreground consumer. Record time, code changes,
   receipt instrumentation and whether the ledger reflects genuine effects.
   Stop if the exercise requires production access or sensitive data.
4. Compare the work with their existing pytest setup. What was easier to
   reproduce or diagnose? Would they keep this in CI? Ask why, what is
   missing, and what would make the tool unnecessary.
5. With permission, follow up after another change. Separate stated intent
   from observed repeat use. Record a continue, revise or stop recommendation
   with supporting evidence, including negative feedback.

Keep private details out of Git. Summarize only consented, de-identified
findings in the [roadmap](../ROADMAP.md) after evaluation.
