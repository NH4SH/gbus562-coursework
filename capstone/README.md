# Crew Handoff Drafts

## What It Does

At a small tree-service company, a crew handoff has to answer three questions: what work was approved, how the crew should get onto the property, and when the office actually confirmed the visit. When those details live in different updates, a draft can accidentally include declined work or a date the customer only proposed. This Python prototype reads fictional job records and puts the current scope, access instructions, confirmed date, and source record in one internal draft. It stops for office review if the information is unsupported. It never schedules a visit, sends a message, or dispatches a crew.

## Demo

**Recording:** [Watch or download the narrated screen recording (3:19, MOV)](crew-handoff-demo.mov). The walkthrough shows fresh Claude calls and labeled saved replays, including how the tool holds an unconfirmed or unsupported handoff for office review.

![Flow diagram: fictional records, read-only lookup, Claude draft, and a check that releases an internal draft or holds it for office review](handoff-flow.svg)

The [capstone run log](runs/log.jsonl) retains all 16 November pilot receipts and appends three new Sonnet runs: the exact BIRCH retest and two new requests. It covers 10 distinct inputs. The [separate Week 7 comparison](../week-07/runs/compare.jsonl) contains the model comparison evidence.

## How to Run

Clone or download this repository, then run these commands from its root with Python 3.11 or newer. No API key is needed for the preloaded examples.

**macOS / Linux**

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r capstone/requirements.txt
.venv/bin/python capstone/web_demo.py
```

**Windows (PowerShell)**

```powershell
py -3 -m venv .venv
.venv\Scripts\python.exe -m pip install -r capstone/requirements.txt
.venv\Scripts\python.exe capstone/web_demo.py
```

Open [the local demo](http://127.0.0.1:8765) if your browser doesn’t open automatically.

### Run the full tool with Claude

1. Set `ANTHROPIC_API_KEY` privately in your terminal using your own Anthropic API key. Do not put the key in source code or the browser.
2. Add `--live` to the launch command above. For example, on macOS: `.venv/bin/python capstone/web_demo.py --live`.
3. Choose **PINE · Confirmed work**, click **Run live model**, and confirm the billable request. This looks up the fictional job through MCP, calls Claude, and checks the new answer against the approved scope, access instructions, and confirmed dispatch record. A new response can be held for review rather than released as a draft.

### Try the saved examples without an API key

Launch without `--live`. Choose a case and click **Replay saved run**. The tool rechecks the saved model output with the same Python safeguards, but it does not request a new model answer. The browser demo does not append to the retained evaluation logs.

### Offline checks

Using the environment created above (on Windows, substitute `.venv\Scripts\python.exe`):

```sh
.venv/bin/python -m unittest discover -s week-06 -p 'test_*.py'
.venv/bin/python -m unittest discover -s capstone -p 'test_*.py'
.venv/bin/python -m unittest discover -s week-07 -p 'test_*.py'
.venv/bin/python week-07/compare.py --plan
```

The test and plan commands do not call the model. The [original evaluation runner](../week-06/evaluate.py) uses fictional records, a local API key and explicit budget acknowledgement; it intentionally refuses to overwrite retained runs. For a new, approved model comparison use a separate scratch copy and follow the [runner documentation](../week-07/prompts.md). Never commit the key, virtual environment, or real customer data.
