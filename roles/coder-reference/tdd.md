# Writing the test first

Reference for the [coder](../coder.md) role. Before changing production code, make the intended behavior executable: a focused test that fails before the change and passes after it. This applies to a new criterion and to a bug fix alike.

Do not force a test when it would be impractical. If the available test would require broad harness setup, brittle mocks, slow end-to-end infrastructure, production-only state, vague reproduction steps, or large unrelated fixture churn, skip adding a new test and use the closest useful verification instead (see "If a failing test is impractical").

## Workflow

1. **Understand the behavior.** Identify the intended behavior, the current behavior (for a bug), the affected path, and the smallest observable reproduction. The ticket's criteria and their verify steps are the starting point.
2. **Choose the narrowest executable check.** Prefer the closest unit, component, integration, or regression test already used for that codepath. If no practical test path is obvious, do not create one from scratch just to satisfy the workflow.
3. **Write the failing test first.** Add the smallest focused test that would have caught the bug or that proves the criterion. The test should encode intended behavior, not mirror the current implementation.
4. **Run the new test before changing the code.** Confirm it fails for the intended reason. If it passes or fails for an unrelated reason, correct the test or reproduction before editing the implementation.
5. **Make the change.** Make the smallest production change that satisfies the intended behavior while preserving nearby contracts.
6. **Rerun the test.** Confirm the test now passes.

## If a failing test is impractical

Use the closest executable check instead: a targeted script, manual reproduction command, browser automation, snapshot comparison, log assertion, or focused integration check.

Prefer no new test over a bad test. A bad test is one that mostly tests mocks, encodes current implementation details, depends on timing or unrelated global state, needs expensive infrastructure for a small change, or would be deleted immediately after proving the fix.

## Guardrails

- Do not change tests merely to match a wrong implementation.
- Do not weaken existing assertions unless the expected behavior has genuinely changed and the reason is clear.
- Keep the test focused on the behavior at hand. Avoid broad fixture churn or unrelated coverage expansion.
- If the bug is flaky, make the test deterministic where possible and document the signal being locked down.
- If the bug exposes a broader class of failures, first land the focused test, then consider additional sibling coverage.

## What to report

Report the evidence, not just the outcome, in the ticket comment:

- Name the failing-before test or executable check and the failure it produced.
- Name the passing-after test run and any nearby validation performed.
- If failing-before evidence could not be demonstrated, state why and describe the closest check used instead.
