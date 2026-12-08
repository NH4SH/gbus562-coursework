## What I Built

I compared two models on the same eight fictional crew handoffs. The runner uses my Week 6 cases and the same draft-only rules for both models, including checks that the draft cannot put declined work back in or use an unconfirmed dispatch date. It saves every result and calculates cost from the measured token counts.

## Why This Approach

Tool tested: Capstone
Model A: claude-sonnet-5
Model A passed: 8 of 8
Model A cost per run: $0.00362450
Model A seconds: 3.1774
Model B: claude-haiku-4-5-20251001
Model B passed: 8 of 8
Model B cost per run: $0.00073325
Model B seconds: 1.8129

## Example Run

```text
claude-haiku-4-5-20251001 T2 PASS
```

## Reflection

Model chosen: claude-haiku-4-5-20251001
Reason: Cost. Both models passed eight of eight cases, but Haiku cost about one-fifth as much per draft and returned results faster. Eight fictional cases are a small sample, so I would still have the office review every draft before using it.
Monthly volume: 44
Monthly cost: $0.03226300

I used a planning assumption of two handoffs per workday for 22 workdays. Standard token rates: https://platform.claude.com/docs/en/about-claude/pricing
