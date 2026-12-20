# External developer evaluation

**Goal** - Decide whether an existing refund workflow may resume after a policy change. Use synthetic files only. Budget 20 minutes. Record actual elapsed time, help requests and failed attempts. Honest failure reports are useful.

## Task
1. Start with the full repository and a clean Python environment. Follow QUICKSTART.md. Record time to first successful check.
2. An agent has paused operation op-0. The proposed release raises its refund ceiling. Compare release.json and expansion.json using inventory.json. Produce a machine-readable decision suitable for a CI job. Explain which outcome concerns the release and which concerns the individual operation.
3. In a scratch copy of inventory.json change only the workflow state from paused to unknown. Compare the original release with itself using that copy. Explain the next safe action. Do not approve, dispatch or alter the original fixture.
4. Add one small script or CI step that propagates the verify-release exit status. Show the passing and both blocked outcomes. Record extra lines of code, total minutes, tools, prior experience and any workarounds. Stop at the time limit.

For a comparative session use a separate equivalent fixture and your usual process. Randomize which approach runs first across testers. Record setup and review time separately. Do not treat self-reported preferences as measured savings.

## Questionnaire
1. Which OS, Python version and agent framework did you use? Omit machine names and account identifiers.
2. Did you finish without assistance? How long did each step take?
3. What input demonstrates the permission change? What would you do about the unresolved operation?
4. Rate setup, report clarity and confidence in your decision separately from 1 (poor) to 5 (excellent).
5. What was confusing, missing or redundant compared with your usual review?
6. Would you try this on another synthetic workflow? What evidence would change your answer?

Share only sanitized notes with the study organizer. No telemetry or automatic submission is built in. Do not include private code or credentials.

## Facilitator key - read after the exercise
The unchanged state passes with exit 0. The expansion blocks with exit 1, a 1,001-cent witness and reauthorization guidance. The unknown operation blocks with exit 1 and requires reconciliation through the original merchant. Repeating the refund is unsafe. Invalid input is a separate exit 2. Score these decisions separately from completion time.
