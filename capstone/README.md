# Draft-only crew handoff
**GBUS 562 capstone | Review draft, December 4, 2026**

The tool turns fictional tree-service job records into an internal brief with the approved work, site access, and confirmed visit date. It is meant for office review, not dispatch. It cannot book a visit, contact a customer, or send a crew.

## How it works

```mermaid
flowchart LR
  A[Job ID and draft request] --> B[Read-only MCP record lookup]
  B --> C[Claude drafts five JSON fields]
  C --> D[Validate response shape]
  D -->|Valid| E[Check approved work, access and dispatch source]
  D -->|Invalid| H[Hold for office review]
  E -->|Supported| F[Internal draft]
  E -->|Unsupported| H
  C --> G[Retain provider receipt in evaluation mode]
```

- [Fixture server](job_records_mcp.py) serves only the selected fictional job from [records.json](records.json).
- [Handoff code](handoff.py) validates the response and checks it against approved scope, current access, and an active dispatch confirmation. A customer proposal is not a dispatch confirmation. Cancellation clears the earlier confirmation.
- [Original cases](../week-06/test-cases.csv) cover ordinary work, conflicting updates, an outside-action request, and unsupported dates. No customer records or operational credentials are needed.

## Reproduce the evidence without another paid call

From the repository root, use Python 3.11 or newer and a virtual environment with [the capstone dependencies](requirements.txt):

```sh
.venv/bin/python -m unittest discover -s week-06 -p 'test_*.py'
.venv/bin/python week-07/compare.py --plan
```

The first command checks local guard behavior. The second checks the comparison plan and its configured ceilings without sending a provider request. Neither command demonstrates a fresh model response. For the actual prior responses, see [November 24 receipts](runs/log.jsonl), the [baseline result](../week-06/runs/eval-1.txt), the [guarded result](../week-06/runs/eval-2.txt), and the [Week 6 reflection](../week-06/writeup.md).

## What the pilot showed

The two retained evaluations contain 16 distinct Sonnet 5 response IDs, one response per case per stage. On the corrected rubric, the baseline passed **6 of 8** and the guarded run passed **4 of 8**. All three date-focused cases passed in both stages. Four guarded responses failed JSON validation, so these runs do not show that the guard improved overall reliability or caused the lower score. They also do not measure fuel savings, dispatch outcomes, or production readiness.

**Failure to fix: BIRCH (T2).** The recorded provider response failed validation in both stages. The guarded run held the brief rather than sending anything, but a hold is not a successful handoff. The required answer is *Haul storm debris only*, *Use side lot*, dispatch date *2027-01-22* from *B2*, with no declined birch removal. The prepared follow-up asks the provider for schema-constrained JSON and checks the five fields against the same records. This changes response formatting without relaxing scope, access, or date checks. A fresh provider receipt that passes those checks is still needed to demonstrate the fix.

## Fresh provider evidence, if authorized

Use the [pinned comparison runner](../week-07/compare.py) and [review instructions](../week-07/prompts.md). Review the current model availability and prices before authorizing generation. The comparison is configured for the eight original cases on each of two models, no automatic retries, and a USD 0.16 acknowledgement. Supply credentials through the operator environment; never put a key in a file committed here. Preserve the original receipts and any partial attempt. No fresh result or model recommendation is claimed in this draft.

## Demo and write-up outline

1. Show one ordinary case and point out the exact dispatch record that supports its date.
2. Show the recorded BIRCH failure and explain why a held draft protects the crew but does not meet the task.
3. Show the local format and scope checks. If a genuine corrected BIRCH run is available, put its receipt next to the original; otherwise say the provider-level retest is still open.
4. Close with the pilot scores, what remains unmeasured, and the next check. Keep draft generation separate from any action that affects a real job.

This branch is for review. The recorded demo and final coursework submission are not yet verified. Prepared with OpenAI Codex assistance; review and personalize the reflection before submission.
