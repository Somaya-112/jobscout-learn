"""GIVEN. Builds the two smolagents agents.

ToolCallingAgent vs CodeAgent: a ToolCallingAgent asks the LLM for structured "call this
tool with these arguments" requests. A CodeAgent has the LLM write Python that we then
execute. ToolCallingAgent is simpler to reason about and safer (no generated code runs
on your machine), so it is a good default for a first production-style project.

`name` and `description` matter if an agent is later used as a MANAGED agent by another
agent (see "Stretch goals" in docs/GUIDE.md).
"""

from __future__ import annotations

from smolagents import LiteLLMModel, ToolCallingAgent

from jobscout.config import Settings
from jobscout.models import Job
from jobscout.store import SeenStore
from jobscout.tools import build_judge_tools, build_scout_tools


def _model(settings: Settings) -> LiteLLMModel:
    # LiteLLM is a thin adapter that lets smolagents talk to many providers.
    # num_retries: free tiers return "429 too many requests" sometimes; retry politely.
    return LiteLLMModel(
        model_id=settings.model_id, api_key=settings.gemini_api_key, num_retries=3
    )


def build_scout(settings: Settings, cache: dict[str, Job], store: SeenStore) -> ToolCallingAgent:
    return ToolCallingAgent(
        tools=build_scout_tools(cache, store),
        model=_model(settings),
        max_steps=6,  # a step = one LLM call. Capping steps caps cost and runaway loops.
        name="scout",
        description="Searches job boards and shortlists promising job ids.",
    )


def build_judge(settings: Settings, cache: dict[str, Job]) -> ToolCallingAgent:
    return ToolCallingAgent(
        tools=build_judge_tools(cache),
        model=_model(settings),
        max_steps=6,
        name="judge",
        description="Scores shortlisted jobs against the candidate profile.",
    )
