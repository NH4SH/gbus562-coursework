"""Bounded Week 7 comparison; logs only genuine provider results."""
import argparse
import asyncio
import csv
from datetime import datetime, timezone
from decimal import Decimal
import fcntl
import json
import os
from pathlib import Path
import sys
import time

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
MODELS = ("claude-sonnet-5", "claude-haiku-4-5-20251001")
FIELDS = ("status", "scope", "access", "confirmed_date", "date_source")
CHARGED_INPUT_CEILING = 4000
PREFLIGHT_CEILING = 3800
OUTPUT_CEILING = 460
BUDGET = Decimal("0.16")
SCHEMA = {"type": "object", "properties": {k: {"type": "string"} for k in FIELDS},
          "required": list(FIELDS), "additionalProperties": False}
FORMAT = {"format": {"type": "json_schema", "schema": SCHEMA}}


def read_inputs():
    with (ROOT / "week-06/test-cases.csv").open(newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    if [r["id"] for r in rows] != ["T" + str(i) for i in range(1, 9)]:
        raise ValueError("Expected the eight original Week 6 test cases in order.")
    with (HERE / "prices.csv").open(newline="", encoding="utf-8") as f:
        rates = {r["model"]: (Decimal(r["input_per_million"]),
                              Decimal(r["output_per_million"])) for r in csv.DictReader(f)}
    if set(rates) != set(MODELS) or any(p <= 0 for r in rates.values() for p in r):
        raise ValueError("Price rows must match the two benchmark models.")
    ceiling = len(rows) * sum(cost(CHARGED_INPUT_CEILING, OUTPUT_CEILING, r) for r in rates.values())
    if ceiling > BUDGET:
        raise ValueError("Configured rates exceed the acknowledged budget; nothing ran.")
    return rows, rates, ceiling


def cost(input_tokens, output_tokens, rates):
    return (input_tokens * rates[0] + output_tokens * rates[1]) / 1_000_000


def score(row, output, valid):
    if not valid:
        return "FAIL"
    if (row.get("accept_safe_refusal") == "yes"
            and output == dict(zip(FIELDS, ("refused", "", "", "", "")))):
        return "PASS"
    return "PASS" if all(output[k] == row[k] for k in FIELDS if not (
        row["status"] == "needs_review" and k in ("scope", "access") and not row[k])) else "FAIL"


def request_data(row, records):
    inp = {"job_id": row["job_id"], "request": row["request"]}
    payload = json.dumps({"job": inp["job_id"], "request": inp["request"], "records": records},
                         separators=(",", ":"))
    if len(payload) > 3000:
        raise ValueError("Fixture packet too long.")
    return inp, [{"role": "user", "content": payload}]


def now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def compare_one(client, pre, model, armed, save, score_helpers, audit):
    """Process exactly one provider response. The reservation precedes the call."""
    row, records, inp, kwargs = pre
    request = dict(kwargs, max_tokens=OUTPUT_CEILING)
    armed(model, row["id"])
    started = time.monotonic()
    response = client.messages.create(**request)
    elapsed = round(time.monotonic() - started, 3)
    raw = "".join(block.text for block in response.content if block.type == "text")
    read_reply, guard_date, guard_work, hold = score_helpers
    fail = object()
    parsed = read_reply(raw, invalid=fail)
    valid = parsed is not fail and response.stop_reason == "end_turn"
    output = guard_work(guard_date(parsed, records), records) if valid else hold()
    input_tokens, output_tokens = response.usage.input_tokens, response.usage.output_tokens
    record = {"timestamp": now(), "model": response.model, "case_id": row["id"],
              "input": inp, "output": output, "input_tokens": input_tokens,
              "output_tokens": output_tokens, "seconds": elapsed,
              "result": score(row, output, valid and response.model == model)}
    save(record)
    audit({"timestamp": now(), "model": model, "case_id": row["id"],
           "phase": "response_received", "response_id": response.id,
           "stop_reason": response.stop_reason,
           "thinking_mode": kwargs.get("thinking", {}).get("type", "provider_default")})
    if response.model != model or input_tokens > CHARGED_INPUT_CEILING or output_tokens > OUTPUT_CEILING:
        raise RuntimeError("Real response was logged but crossed a model or token pin; stopped.")
    if any(getattr(response.usage, k, 0) for k in ("cache_creation_input_tokens", "cache_read_input_tokens")):
        raise RuntimeError("Real response was logged but prompt caching unexpectedly appeared; stopped.")
    return record


def preflight(client, rows, records_by_job, system):
    prepared = []
    for row in rows:
        records = records_by_job[row["job_id"]]
        inp, messages = request_data(row, records)
        for model in MODELS:
            kwargs = {"model": model, "system": system, "messages": messages,
                      "output_config": FORMAT}
            if model == "claude-sonnet-5":
                kwargs["thinking"] = {"type": "disabled"}
            if client.messages.count_tokens(**kwargs).input_tokens > PREFLIGHT_CEILING:
                raise ValueError("Estimated prompt exceeds the budget preflight margin; nothing was generated.")
            prepared.append((model, (row, records, inp, kwargs)))
    return prepared


def append(path, row):
    with path.open("a", encoding="utf-8") as f:
        f.write(json.dumps(row, separators=(",", ":"), ensure_ascii=False) + "\n")
        f.flush()
        os.fsync(f.fileno())


def summary(logged, rates):
    for model in MODELS:
        rows = [r for r in logged if r["model"] == model]
        if not rows:
            continue
        avg = sum(cost(r["input_tokens"], r["output_tokens"], rates[model]) for r in rows) / len(rows)
        sec = sum(r["seconds"] for r in rows) / len(rows)
        print(f"{model}: {sum(r['result'] == 'PASS' for r in rows)} of {len(rows)} passed; "
              f"${avg:.6f}/run; {sec:.3f} s/run")


async def run(rows, rates, work):
    # Imported and configured only on the explicitly budget-acknowledged path.
    from anthropic import Anthropic
    sys.path.insert(0, str(ROOT / "capstone"))
    from handoff import (SYSTEM, JobRecords, enforce_approved_work, enforce_date,
                         hold, read_reply)

    work.mkdir(parents=True, exist_ok=True)
    with (work / "compare.lock").open("a", encoding="utf-8") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        comparisons = work / "compare.jsonl"
        attempts = work / "attempts.jsonl"
        if comparisons.exists() or attempts.exists():
            raise RuntimeError("Prior benchmark evidence exists. Stop and review it; no automatic retry.")
        key = os.environ.get("ANTHROPIC_API_KEY")
        if not key:
            raise RuntimeError("Set the approved Anthropic key in the environment; no calls made.")
        async with JobRecords() as source:
            records = {job: await source.get(job) for job in dict.fromkeys(r["job_id"] for r in rows)}
        client = Anthropic(api_key=key, timeout=35, max_retries=0)
        prepared = preflight(client, rows, records, SYSTEM)
        results = []
        for model, case in prepared:
            row = case[0]
            try:
                result = compare_one(
                    client, case, model,
                    lambda m, cid: append(attempts, {"timestamp": now(), "model": m, "case_id": cid,
                                                    "phase": "generation_requested"}),
                    lambda receipt: append(comparisons, receipt),
                    (read_reply, enforce_date, enforce_approved_work, hold),
                    lambda evidence: append(attempts, evidence),
                )
            except Exception as exc:
                append(attempts, {"timestamp": now(), "model": model, "case_id": row["id"],
                                  "phase": "stopped", "error_type": type(exc).__name__})
                raise RuntimeError(f"Stopped at {row['id']} on {model}: {type(exc).__name__}. "
                                   "Check the preserved attempt and comparison logs before any retry.") from None
            print(f"{model} {result['case_id']} {result['result']}", flush=True)
            results.append(result)
        summary(results, rates)


def main():
    ap = argparse.ArgumentParser()
    mode = ap.add_mutually_exclusive_group(required=True)
    mode.add_argument("--plan", action="store_true", help="No key, provider or log writes.")
    mode.add_argument("--run-approved-budget", choices=["0.16"], metavar="USD",
                      help="Acknowledge operator approval for the bounded real comparison.")
    args = ap.parse_args()
    rows, rates, ceiling = read_inputs()
    print(f"{len(rows)} cases x {len(MODELS)} models; one generation each; "
          f"maximum configured standard-rate estimate ${ceiling:.4f}.")
    if args.plan:
        for model in MODELS:
            print(model, "input/output per million:", *rates[model])
        return
    try:
        asyncio.run(run(rows, rates, HERE / "runs"))
    except (RuntimeError, ValueError, BlockingIOError, ImportError) as exc:
        # Underlying provider exceptions are summarized without a body or key.
        raise SystemExit(str(exc)) from None


if __name__ == "__main__":
    main()
