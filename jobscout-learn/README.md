# JobScout

Two cooperating [smolagents](https://github.com/huggingface/smolagents) agents, a **Scout** and a **Judge**, run inside a small **agent harness**. Together they search remote job boards, decide which postings really fit your profile, and alert you by **email**, **desktop notification** and optional **phone push**.

Runs on the **free Gemini API**. Built as a learning project: read `docs/GUIDE.md` first.

## Architecture

```mermaid
flowchart LR
    CLI[jobscout CLI] --> H{{Harness}}
    H -- task + feedback --> S[Scout agent]
    S -- search_jobs --> API[(Remotive API)]
    S -- shortlist ids --> H
    H -- candidates --> J[Judge agent]
    J -- verdicts + feedback --> H
    H -- validate, dedupe, cap --> G[select_alerts]
    G --> D[deliver_alert]
    D --> E[Gmail]
    D --> N[Desktop / ntfy push]
    D --> ST[(seen.json)]
```

| Piece | Job | Why |
|---|---|---|
| **Scout** (recall) | Picks keywords, searches, shortlists plausible jobs | Cheap and fast. Only sees compact job cards |
| **Judge** (precision) | Scores each shortlisted job 1-10 against your profile | Strict reviewer with its own prompt and tool |
| **Harness** (plain Python) | Runs the agents, relays messages, validates output, sends alerts | Agents are unreliable, so anything risky lives in code |

## Design decisions

- **Agents return ids and scores only.** The harness looks up job facts in its own cache, so an LLM cannot invent a company or link in your email.
- **Typed messages and validation.** Agent output is parsed and validated (`parse_agent_json`, `Verdict.from_dict`, `select_alerts`) before it is trusted.
- **Agents cannot send anything.** Only `deliver_alert` in the harness can, and the recipient comes from config, not from an LLM. This limits damage from prompt injection in job descriptions.
- **Bounded loops.** `MAX_ROUNDS`, `MAX_ALERTS`, agent `max_steps` and retry limits protect your free quota and your inbox.
- **Feedback loop.** If few jobs score well, the Judge tells the Scout what to search next, which makes the two agents genuinely communicate.
- **Testable without an LLM.** `tests/test_pipeline.py` swaps in fake agents.

## Quickstart (Windows PowerShell)

```powershell
python -m venv .venv; .\.venv\Scripts\Activate.ps1
pip install -e ".[dev]"
copy .env.example .env             # add GEMINI_API_KEY (free) and Gmail app password
copy profile.example.md profile.md # describe yourself
pytest                             # red until you finish the 6 exercises in docs/GUIDE.md
jobscout --dry-run -v              # prints alerts and the agent transcript, sends nothing
jobscout                           # real run
```

## Project layout

```
src/jobscout/
  models.py      Job, Verdict (typed messages)         <- exercise 1
  store.py       remembers alerted jobs                <- exercise 2
  tools.py       tools agents can call                 <- exercise 3
  prompts.py     agent prompts                         <- exercise 4
  harness.py     orchestration + guardrails            <- exercises 5, 6
  agents.py      builds Scout and Judge
  sources.py     job board client
  notifiers.py   email / desktop / phone
  config.py, cli.py
tests/           pytest, no network or API key needed
solutions/       reference answers (try first!)
docs/GUIDE.md    step-by-step learning guide
```

## Roadmap

Second job source, numeric evaluation set for the Judge, Telegram alerts, a third "Notifier" agent.

## License

MIT
