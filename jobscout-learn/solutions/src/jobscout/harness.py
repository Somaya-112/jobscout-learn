"""THE AGENT HARNESS: the plain-Python program that runs the agents.

An agent is only the LLM + tools. The harness is everything around it that makes it safe,
repeatable and debuggable:

    * it decides WHEN each agent runs and WHAT it is told        (orchestration)
    * it carries messages between agents                         (communication)
    * it validates everything an LLM returns before using it     (guardrails)
    * it owns side effects: dedup, email, notifications          (permissions)
    * it stops runaway behaviour: max rounds, max alerts         (limits)
    * it records a transcript of who said what                   (observability)

Flow of one run (a "round" repeats at most max_rounds times):

    harness --task--> SCOUT --shortlist ids--> harness --candidates--> JUDGE
        ^                                                                 |
        +-------------- feedback ("search for intern roles") -------------+
    harness validates the verdicts, then alerts you. Agents never send anything.

The LLMs only return IDS and SCORES. The harness looks the job up in its own cache, so an
LLM can never put a made-up company or link into your email.
"""

from __future__ import annotations

import json
import logging
from dataclasses import dataclass, field
from string import Template

from jobscout import notifiers
from jobscout.agents import build_judge, build_scout
from jobscout.config import Settings
from jobscout.models import Job, Verdict
from jobscout.prompts import JUDGE_TASK, SCOUT_TASK
from jobscout.store import SeenStore

log = logging.getLogger(__name__)

MAX_CANDIDATES = 8  # how many jobs the Scout may hand to the Judge per round


@dataclass(frozen=True)
class Message:
    """One line of the transcript, so you can SEE the agents 'talking'."""

    sender: str
    receiver: str
    content: str


@dataclass
class RunReport:
    rounds: int = 0
    reviewed: int = 0
    alerts: list[tuple[Job, Verdict]] = field(default_factory=list)
    transcript: list[Message] = field(default_factory=list)


# --------------------------------------------------------------------------- guardrails
def parse_agent_json(raw: object) -> dict:
    """SOLUTION(5): turn whatever an agent returned into a dict.

    Real LLMs rarely return clean JSON. You will see all of these:
        {"shortlist": [...]}                         <- already a dict
        '{"shortlist": [...]}'                       <- a clean string
        'Sure! Here you go:\\n```json\\n{...}\\n```'     <- chatter + markdown fence

    Rules:
      * if raw is already a dict, return it
      * otherwise: str(raw), find the FIRST "{" and the LAST "}", json.loads that slice
      * if there is no JSON object, or it is invalid, raise ValueError
        (json.JSONDecodeError is already a ValueError, so you can let it propagate)

    Hints: isinstance(), str.find(), str.rfind(), slicing text[start:end + 1].
    Check yourself:  pytest tests/test_harness_parts.py -k parse
    """
    if isinstance(raw, dict):
        return raw
    text = str(raw)
    start, end = text.find("{"), text.rfind("}")
    if start == -1 or end <= start:
        raise ValueError(f"no JSON object in agent output: {text[:80]!r}")
    return json.loads(text[start : end + 1])  # JSONDecodeError is a ValueError too


def select_alerts(
    verdicts: list[Verdict],
    cache: dict[str, Job],
    store: SeenStore,
    threshold: int,
    limit: int,
) -> list[tuple[Job, Verdict]]:
    """SOLUTION(6): decide which verdicts become real alerts. This is the main guardrail.

    Keep a (job, verdict) pair only if ALL of these are true:
      * verdict.job_id exists in `cache`        (otherwise the LLM hallucinated an id)
      * the job is not already seen in `store`
      * verdict.score >= threshold
    Also:
      * if the same job_id appears twice, keep the verdict with the higher score
      * sort the result by score, best first
      * return at most `limit` pairs

    Hints: a dict keyed by job id is a neat way to de-duplicate; sorted(..., key=...,
    reverse=True); list slicing [:limit].
    Check yourself:  pytest tests/test_harness_parts.py -k select
    """
    best: dict[str, tuple[Job, Verdict]] = {}
    for verdict in verdicts:
        job = cache.get(verdict.job_id)
        if job is None:                      # hallucinated id
            continue
        if store.is_seen(job.id) or verdict.score < threshold:
            continue
        if job.id not in best or verdict.score > best[job.id][1].score:
            best[job.id] = (job, verdict)    # keep the highest score per job
    ranked = sorted(best.values(), key=lambda pair: pair[1].score, reverse=True)
    return ranked[:limit]


# ------------------------------------------------------------------------------- given
def format_candidates(jobs: list[Job]) -> str:
    """GIVEN. Turn jobs into the text block the Judge reads (kept short on purpose)."""
    blocks = []
    for j in jobs:
        blocks.append(
            f"- id: {j.id}\n  title: {j.title}\n  company: {j.company}\n"
            f"  tags: {', '.join(j.tags[:6])}\n  snippet: {j.description[:300]}"
        )
    return "\n".join(blocks)


def deliver_alert(settings: Settings, store: SeenStore, job: Job, verdict: Verdict) -> None:
    """GIVEN. The ONLY place where anything leaves the machine.

    Order matters: send first, remember second. If sending fails, the job is NOT marked
    as seen, so you will be alerted on a later run instead of silently missing it.
    """
    subject = f"[JobScout {verdict.score}/10] {job.title} at {job.company}"
    body = f"{job.title} at {job.company}\n\nWhy it fits ({verdict.score}/10):\n" \
           f"{verdict.reason}\n\nApply: {job.url}\n"
    if settings.dry_run:
        print(f"\n--- DRY RUN ALERT ---\n{subject}\n{body}")
    else:
        notifiers.send_email(settings, subject, body)
        notifiers.notify_desktop("New job match", f"{job.title} at {job.company}")
        if settings.ntfy_topic:
            notifiers.notify_phone(settings.ntfy_topic, subject, verdict.reason, job.url)
    store.add(job.id)


class Harness:
    def __init__(self, settings: Settings, store: SeenStore, scout=None, judge=None):
        self.settings = settings
        self.store = store
        self.cache: dict[str, Job] = {}  # shared memory: Scout writes, Judge + harness read
        # Injecting scout/judge lets tests use fake agents (no LLM, no network, no quota).
        self.scout = scout
        self.judge = judge

    def run(self) -> RunReport:
        s = self.settings
        if not JUDGE_TASK.strip():
            raise NotImplementedError("Write JUDGE_TASK in src/jobscout/prompts.py (exercise 4).")

        report = RunReport()
        profile = s.read_profile()
        scout = self.scout or build_scout(s, self.cache, self.store)
        judge = self.judge or build_judge(s, self.cache)
        judged: set[str] = set()  # ids already reviewed in earlier rounds
        feedback = "none (this is the first round)"

        for round_no in range(1, s.max_rounds + 1):
            report.rounds = round_no

            # ---- 1. harness -> scout: give it its task (plus the Judge's last feedback)
            scout_task = Template(SCOUT_TASK).safe_substitute(
                profile=profile, keywords=", ".join(s.keywords),
                feedback=feedback, max_candidates=MAX_CANDIDATES,
            )
            report.transcript.append(Message("harness", "scout", scout_task))
            try:
                scout_out = parse_agent_json(scout.run(scout_task))
            except ValueError as exc:
                log.warning("Scout returned unusable output: %s", exc)
                break

            # ---- 2. validate: keep only ids that really exist and are new to the Judge
            ids = list(dict.fromkeys(  # dict.fromkeys removes duplicates, keeps order
                i for i in scout_out.get("shortlist", []) if i in self.cache and i not in judged
            ))[:MAX_CANDIDATES]
            if not ids:
                break
            judged.update(ids)
            jobs = [self.cache[i] for i in ids]
            report.reviewed += len(jobs)
            report.transcript.append(Message("scout", "judge", format_candidates(jobs)))

            # ---- 3. harness -> judge: score the shortlist
            judge_task = Template(JUDGE_TASK).safe_substitute(
                profile=profile, candidates=format_candidates(jobs), threshold=s.score_threshold,
            )
            try:
                judge_out = parse_agent_json(judge.run(judge_task))
            except ValueError as exc:
                log.warning("Judge returned unusable output: %s", exc)
                break

            verdicts: list[Verdict] = []
            for item in judge_out.get("verdicts", []):
                try:
                    verdicts.append(Verdict.from_dict(item))
                except (KeyError, ValueError, TypeError) as exc:
                    log.warning("Dropping malformed verdict %r: %s", item, exc)
            feedback = str(judge_out.get("feedback") or "").strip()
            report.transcript.append(
                Message("judge", "scout", feedback or "(no feedback: enough good matches)")
            )

            # ---- 4. the harness, not the agents, decides what becomes an alert
            room = s.max_alerts_per_run - len(report.alerts)
            for job, verdict in select_alerts(verdicts, self.cache, self.store,
                                              s.score_threshold, room):
                try:
                    deliver_alert(s, self.store, job, verdict)
                    report.alerts.append((job, verdict))
                except Exception:
                    log.exception("Delivery failed for %s", job.id)

            # ---- 5. stop if the Judge is satisfied (no feedback) or we hit the cap
            if not feedback or len(report.alerts) >= s.max_alerts_per_run:
                break
        return report
