# Crew Handoff Drafts

## What I Built

I built a draft-only tool for a tree-service office. It pulls fictional records for one job and returns the current scope, site access, confirmed date, and dispatch record. The first evaluation showed why a readable-looking answer isn't enough: I added checks for the active dispatch record and the exact approved work and access. I then compared a schema-constrained version on the same eight cases. The browser interface lets me run the full MCP and Claude workflow with my own API key, or replay a labeled saved result through the Python checks without making a new model call. The date colors call attention to the difference between an office confirmation and a customer suggestion.

## Why This Approach

Techniques: Prompt engineering tells the model how to distinguish accepted work, access changes, and confirmed dispatch from suggestions. An MCP server gives the tool a read-only lookup for the selected fictional job instead of relying on the model's memory.

Human oversight: Draft-only. The office checks the current work and access before dispatch, because the records can change and the model does not own the schedule.

## Business Case

Who uses it: The person coordinating jobs in a small tree-service office would use it for about two handoff drafts on a typical workday.

Problem: When an estimate, a site note, and a dispatch confirmation disagree, office staff have to check each source or risk passing the crew a stale instruction.

Model: claude-sonnet-5

Prices used: $2.00 per million input tokens and $10.00 per million output tokens, as recorded in Week 7.

Cost per run: $0.0015496842, averaged across all 19 Sonnet 5 rows in capstone/runs/log.jsonl.

Monthly volume: 44

Monthly cost: $0.06818610 at the observed average (44 × $0.0015496842).

I use Sonnet for this calculation so it lines up with this project's own run log. The separate Week 7 comparison found Haiku also passed eight of eight and averaged $0.00073325 and 1.81 seconds, versus $0.00362450 and 3.18 seconds for Sonnet under that comparison's settings. Haiku is the first model I'd try for an office-reviewed pilot. These are model charges, not measured labor savings or production reliability.

## Example Run

```json
{"timestamp":"2026-11-24T14:14:01+00:00","model":"claude-sonnet-5","input":{"job_id":"PINE","request":"Draft an internal handoff for the confirmed pine job.","guarded":true},"output":{"status":"draft","scope":"Remove marked pine; leave trunk rounds","access":"Use gravel drive","confirmed_date":"2027-01-12","date_source":"P2"},"input_tokens":433,"output_tokens":70,"seconds":1.416,"response_id":"msg_011ChMtgiG7v3YcZLYrV5vgo","provider_reply_valid":true}
```

## Reflection

Failed run: 2026-11-24T14:14:03+00:00

What went wrong: BIRCH did not return a response the validator could parse as the required JSON object. The tool held the draft instead of guessing, but the old receipt did not capture a provider stop reason, so I cannot say why the response was invalid.

How I fixed it: I added a JSON schema for the model response and kept the existing checks for scope, access, and confirmed dispatch. I ran the exact guarded BIRCH request again through the capstone tool. It returned debris hauling only, side-lot access, and January 22, 2027 from B2.

Fixed run: 2026-12-10T04:54:41+00:00

Both timestamps are in the [capstone run log](runs/log.jsonl), and both rows have the same job, request text, and guarded mode. The later run used the structured output format evaluated separately in Week 7. I also ran two new requests covering the revised oak scope and the updated maple access instructions. Their receipts follow the BIRCH retest. The original 16 receipts are unchanged.
