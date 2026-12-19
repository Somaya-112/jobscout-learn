"""GIVEN. The `jobscout` command."""

from __future__ import annotations

import argparse
import logging
import time

from jobscout.config import load_settings
from jobscout.harness import Harness
from jobscout.store import SeenStore

log = logging.getLogger("jobscout")


def run_once(settings):
    report = Harness(settings, SeenStore(settings.seen_path)).run()
    print(f"\nRounds: {report.rounds} | reviewed: {report.reviewed} | "
          f"alerted: {len(report.alerts)}")
    for job, verdict in report.alerts:
        print(f" - [{verdict.score}/10] {job.title} at {job.company}\n   {verdict.reason}")
    return report


def main() -> None:
    parser = argparse.ArgumentParser(
        prog="jobscout", description="Scout + Judge agents that alert you about matching jobs."
    )
    parser.add_argument("--loop", action="store_true", help="keep running instead of once")
    parser.add_argument("--interval", type=int, default=120, help="minutes between runs (--loop)")
    parser.add_argument("--dry-run", action="store_true", help="print alerts, send nothing")
    parser.add_argument("-v", "--verbose", action="store_true",
                        help="also print the Scout/Judge transcript")
    args = parser.parse_args()

    logging.basicConfig(level=logging.INFO if args.verbose else logging.WARNING)
    settings = load_settings(dry_run=args.dry_run)
    settings.validate()

    while True:
        try:
            report = run_once(settings)
            if args.verbose:
                print("\n=== TRANSCRIPT ===")
                for m in report.transcript:
                    print(f"[{m.sender} -> {m.receiver}] {m.content[:400]}\n")
        except Exception:  # one bad run must not kill --loop
            log.exception("Run failed")
        if not args.loop:
            break
        time.sleep(args.interval * 60)


if __name__ == "__main__":
    main()
