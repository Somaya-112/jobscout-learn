"""Remembers which jobs we already alerted about, in a small JSON file (seen.json).

Why code and not the prompt? An LLM can forget or invent. A set lookup cannot.
"""

from __future__ import annotations

import json
import os
from pathlib import Path

from jobscout.models import Job


class SeenStore:
    def __init__(self, path: Path):
        self.path = Path(path)

    def _load(self) -> set[str]:
        """GIVEN. Read the JSON list from disk and return it as a set (empty if no file)."""
        if not self.path.exists():
            return set()
        return set(json.loads(self.path.read_text(encoding="utf-8")))

    def is_seen(self, job_id: str) -> bool:
        """GIVEN."""
        return job_id in self._load()

    def add(self, job_id: str) -> None:
        """TODO(2a): remember job_id so is_seen(job_id) is True, even in a NEW SeenStore.

        Steps:
          1. load the current set            (self._load())
          2. add job_id to it
          3. write it back as a JSON list    (self.path.write_text(json.dumps(sorted(...))))
        Stretch (what production code does): write to a temp file first, then
        os.replace(tmp, self.path), so a crash can't leave half a file.

        """
        seen = self._load()
        seen.add(job_id)
        tmp = self.path.with_suffix(".tmp")           # write to a temp file first ...
        tmp.write_text(json.dumps(sorted(seen)), encoding="utf-8")
        os.replace(tmp, self.path)                    # ... then swap it in atomically

        

    def filter_unseen(self, jobs: list[Job]) -> list[Job]:
        """TODO(2b): return only the jobs whose id is NOT in the seen set, keeping order.

        Hint: load the set ONCE (not once per job) and use a list comprehension.
        Check yourself:  pytest tests/test_store.py
        """
        seen = self._load()

                                 # load ONCE, not once per job
        return [job for job in jobs if job.id not in seen]
        
