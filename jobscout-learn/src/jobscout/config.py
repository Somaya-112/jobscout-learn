"""GIVEN. Settings come from environment variables (optionally a .env file).

Why a frozen dataclass? One typed object is passed around instead of reading
os.environ everywhere, and `frozen=True` stops code from changing it by accident.
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv


@dataclass(frozen=True)
class Settings:
    gemini_api_key: str
    model_id: str
    gmail_user: str
    gmail_app_password: str
    ntfy_topic: str | None
    keywords: list[str]
    profile_path: Path
    seen_path: Path
    dry_run: bool = False
    score_threshold: int = 7      # only jobs scored >= this get an alert
    max_rounds: int = 2           # max Scout <-> Judge back-and-forth rounds
    max_alerts_per_run: int = 5   # hard cap so a confused agent cannot spam you

    def read_profile(self) -> str:
        if not self.profile_path.exists():
            raise FileNotFoundError(
                f"{self.profile_path} not found. Copy profile.example.md to "
                f"{self.profile_path} and edit it."
            )
        return self.profile_path.read_text(encoding="utf-8")

    def validate(self) -> None:
        """Fail early with a readable message instead of deep inside an agent run."""
        missing = []
        if not self.gemini_api_key:
            missing.append("GEMINI_API_KEY")
        if not self.dry_run:
            if not self.gmail_user:
                missing.append("GMAIL_USER")
            if not self.gmail_app_password:
                missing.append("GMAIL_APP_PASSWORD")
        if missing:
            raise SystemExit(f"Missing required settings: {', '.join(missing)} (see .env.example)")


def load_settings(dry_run: bool = False) -> Settings:
    load_dotenv()
    env = os.environ.get
    keywords = env("JOB_KEYWORDS", "python intern,machine learning,junior developer")
    return Settings(
        gemini_api_key=env("GEMINI_API_KEY", ""),
        model_id=env("MODEL_ID", "gemini/gemini-2.5-flash"),
        gmail_user=env("GMAIL_USER", ""),
        gmail_app_password=env("GMAIL_APP_PASSWORD", "").replace(" ", ""),
        ntfy_topic=env("NTFY_TOPIC") or None,
        keywords=[k.strip() for k in keywords.split(",") if k.strip()],
        profile_path=Path(env("PROFILE_PATH", "profile.md")),
        seen_path=Path(env("SEEN_PATH", "seen.json")),
        dry_run=dry_run,
        score_threshold=int(env("SCORE_THRESHOLD", "7")),
        max_rounds=int(env("MAX_ROUNDS", "2")),
        max_alerts_per_run=int(env("MAX_ALERTS", "5")),
    )
