# Learning guide

You will fill in **6 small blanks** (marked `TODO(n)`). Each has a test that turns green when you are right. Everything else is written and commented for you to read.

Rule of thumb: try each exercise for 15-20 minutes before opening `solutions/`.

---

## Part 0. The vocabulary (read once)

- **LLM**: the language model (Gemini). It only turns text into text.
- **Tool**: a Python function the LLM may ask to run (`search_jobs`). The LLM sees its *name*, *docstring* and *type hints*, so the docstring is an instruction manual.
- **Agent**: an LLM in a loop. Each loop *step* it either calls a tool or finishes with `final_answer`. smolagents runs this loop for you.
- **Multi-agent**: several agents with different jobs and prompts. Ours are the Scout (find) and the Judge (decide).
- **Harness**: the normal Python program around the agents. It starts them, passes messages, checks their output, enforces limits, and does anything with side effects (email). Agents are creative but unreliable, so the harness is where reliability comes from.

How the agents "talk": the harness gives the Scout a task, takes back a JSON shortlist, gives the Judge the candidates, takes back JSON verdicts plus *feedback*, and feeds that feedback into the Scout's next round. Run with `-v` to see this transcript.

---

## Part 1. Setup

```powershell
python -m venv .venv; .\.venv\Scripts\Activate.ps1
pip install -e ".[dev]"
pytest
```

You should see about 23 failures. That is correct: each failure is a blank waiting for you. (`-e` means "editable": your changes take effect immediately.)

Get a free Gemini key at https://aistudio.google.com/apikey, copy `.env.example` to `.env`, and paste it in.

---

## Part 2. The exercises (do them in this order)

### Exercise 1: `Verdict.from_dict` in `models.py`
**What:** turn the Judge's dict into a `Verdict`, clamping the score to 1-10 and rejecting blank reasons.
**Why:** LLM output is untrusted input, like a web form. Validate at the boundary.
**Check:** `pytest tests/test_models.py`
**Interview line:** "I treat model output as untrusted and validate it into typed objects."

### Exercise 2: `SeenStore.add` and `filter_unseen` in `store.py`
**What:** persist alerted job ids in `seen.json` and filter them out.
**Why:** dedup must be reliable, so it is code, not a prompt instruction.
**Check:** `pytest tests/test_store.py`
**Interview line:** "Deterministic state lives in code. The LLM only does judgment."

### Exercise 3: the `search_jobs` tool body in `tools.py`
**What:** call the job API, hide already-seen jobs, store the rest in the shared `cache`, return small cards.
**Why:** the cache is the team's shared memory. Small cards mean fewer tokens, which matters on a free tier.
**Check:** `pytest tests/test_tools.py`
**Interview line:** "Tools give the agent capabilities. The docstring is the interface the LLM reads."

### Exercise 4: `JUDGE_TASK` in `prompts.py`
**What:** write the Judge's prompt: scoring rubric, rules, and the exact JSON output format.
**Why:** a prompt is the agent's source code. The output format is a contract with the harness.
**Check:** `pytest tests/test_pipeline.py::test_judge_prompt_contract`
**Interview line:** "Scout optimizes recall, Judge optimizes precision, each with its own prompt."

### Exercise 5: `parse_agent_json` in `harness.py`
**What:** extract a JSON object from messy LLM text (fences, chatter).
**Why:** models wrap JSON in text all the time. This is one of the most common real-world agent bugs.
**Check:** `pytest tests/test_harness_parts.py -k parse`

### Exercise 6: `select_alerts` in `harness.py`
**What:** the main guardrail. Drop hallucinated ids, seen jobs and low scores; keep the best verdict per job; sort; cap.
**Why:** the harness, not an LLM, decides what reaches your inbox.
**Check:** `pytest tests/test_harness_parts.py -k select`

When all are done, run the whole suite: `pytest` should be green, including `test_pipeline.py`, which runs the full harness with *fake* agents.

---

## Part 3. Run it for real

```powershell
jobscout --dry-run -v
```

Read the transcript: `harness -> scout`, `scout -> judge`, `judge -> scout`. Then remove `--dry-run` for real emails. To run on a schedule, use `jobscout --loop --interval 120` or Windows Task Scheduler.

Free-tier tips: keep `MAX_ROUNDS=2`, and if you see rate-limit (429) messages, wait a minute. `num_retries=3` already retries for you.

---

## Part 4. Read the given code (in this order)

1. `config.py`: settings in one typed object.
2. `sources.py`: turns the job API into `Job` objects.
3. `agents.py`: how a smolagents agent is built (model + tools + `max_steps`).
4. `harness.py`, class `Harness.run`: the five commented steps of one round. This is the file to know best.
5. `notifiers.py` and `deliver_alert`: why "send first, remember second".

---

## Part 5. Interview cheat sheet

**What did you build?** Two cooperating agents inside a harness that finds jobs matching my profile and alerts me. The Scout searches, the Judge scores, and feedback flows back so the Scout refines its searches.

**What is a harness and why?** The deterministic code around the agents: orchestration, validation, limits, side effects, logging. LLMs are probabilistic, so I keep anything risky out of their hands.

**Why two agents?** Different goals (recall vs precision), different prompts and tools, and each can be debugged and tested separately.

**How do they communicate?** Typed JSON messages relayed by the harness, plus a bounded feedback loop (`MAX_ROUNDS`).

**How do you handle hallucination?** Agents return only ids and scores. The harness resolves ids from its own cache and drops unknown ones.

**How do you test non-deterministic agents?** Fake agents for pipeline tests, unit tests for each guardrail, and a prompt-contract test.

**Prompt injection?** Job descriptions are untrusted text. Agents cannot send email, the recipient is fixed in config, and alerts are capped.

**Why ToolCallingAgent, not CodeAgent?** It does not execute LLM-generated code on my machine, and it is easier to reason about.

**Why not let an LLM manager route between agents?** smolagents supports that (`managed_agents`), but free-tier models route unreliably. A deterministic harness is more predictable and cheaper. I know the trade-off.

**Limits on a free tier?** Compact cards, `max_steps`, `max_rounds`, retries.

---

## Stretch goals

1. Add a second source (for example another job board) in `sources.py`.
2. Build a tiny evaluation set: 20 jobs you label yes/no, and measure the Judge's precision.
3. Try the `managed_agents` pattern: a manager `ToolCallingAgent(managed_agents=[scout, judge])`, and compare reliability.
4. Make a third agent, the Notifier, that drafts a friendlier email (the harness still sends it).
5. Add Telegram alerts in `notifiers.py`.
