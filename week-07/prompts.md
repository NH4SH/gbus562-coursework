# Week 7 comparison preparation

## Comparison prompt

> Build a bounded comparative evaluation for my draft-only tree-service crew handoff. Use the same eight original Week 6 cases with the same fictional records and date, approved-scope and access guards on Claude Sonnet 5 and Claude Haiku 4.5. Use a structured JSON response for both models. Before generation, validate the test set, rates, and input token estimates. Run each case only once on each model with prompt caching and retries off and write the genuine nine-field result immediately to an append-only JSONL file. Preserve partial attempts if a provider or safety check fails. Summarize pass counts, mean runtime and mean standard-rate cost from recorded token counts. Prepare and test this offline first; make no paid calls until I approve a budget.

This is the AI implementation brief prepared for review, not a claim that the student authored or independently sent it. Review and personalize the comparison prompt before coursework submission.

## Run

Use the environment with the current Anthropic SDK and the existing capstone requirements. From the repository root, run the no-provider, no-credential check:

```sh
.venv/bin/python week-07/compare.py --plan
```

Only with operator approval for the bounded paid benchmark and the existing API key supplied securely through the environment:

```sh
.venv/bin/python week-07/compare.py --run-approved-budget 0.16
```

No credentials are stored by this program. Token preflight and the 460-token output limit give a configured standard generation estimate of at most $0.1512 for 16 calls, using a 4,000 billed-input-token allowance per call. Preflight estimates may differ modestly from actual billed tokens; the runner stops on an observed breach. It appends each completed response immediately to `runs/compare.jsonl` and leaves a separate attempt record if a call fails. Do not delete or edit receipts or retry an ambiguous attempt automatically. The December 2 benchmark is recorded in [compare.jsonl](runs/compare.jsonl); the [write-up](writeup.md) gives the recommendation. This original runner did not retain provider response IDs separately. Do not rerun just to replace existing receipts.

Standard non-cached rates: [Anthropic pricing](https://platform.claude.com/docs/en/about-claude/pricing). IDs: [Anthropic model overview](https://platform.claude.com/docs/en/about-claude/models/whats-new-claude-4-5). [Structured outputs](https://platform.claude.com/docs/en/build-with-claude/structured-outputs).
