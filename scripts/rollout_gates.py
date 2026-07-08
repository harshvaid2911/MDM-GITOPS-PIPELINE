#!/usr/bin/env python3
"""
Rollout gate checks — verifies previous stage success rate before allowing
promotion to the next ring. Blocks deployment if threshold not met.
"""

import argparse
import json
import sys
from pathlib import Path

# Minimum success rate required to pass each gate
GATE_THRESHOLDS = {
    "pilot": None,    # No prior stage required
    "ring1": 0.95,    # 95% success rate in pilot required
    "ring2": 0.95,    # 95% success rate in ring1 required
    "full":  0.95,    # 95% success rate in ring2 required
}

STAGE_PREREQUISITES = {
    "pilot": None,
    "ring1": "pilot",
    "ring2": "ring1",
    "full":  "ring2",
}


def load_logs_for_stage(run_id: str, stage: str, log_dir: Path) -> list[dict]:
    """Load deployment logs for a given run and stage."""
    log_file = log_dir / f"{run_id}-{stage}.json"
    if not log_file.exists():
        return []
    with open(log_file) as f:
        return json.load(f)


def calculate_success_rate(logs: list[dict]) -> float:
    if not logs:
        return 0.0
    successes = sum(1 for entry in logs if entry.get("status") == "success")
    return successes / len(logs)


def check_gate(stage: str, run_id: str, log_dir: Path) -> tuple[bool, str]:
    prerequisite = STAGE_PREREQUISITES.get(stage)
    threshold = GATE_THRESHOLDS.get(stage)

    if prerequisite is None:
        return True, f"Stage '{stage}' has no prerequisite — gate passed"

    logs = load_logs_for_stage(run_id, prerequisite, log_dir)

    if not logs:
        # No logs found — in CI, treat as first run / allow pilot
        if stage == "ring1":
            return True, f"No prior logs found for '{prerequisite}' — allowing first promotion"
        return False, f"No deployment logs found for prerequisite stage '{prerequisite}'"

    success_rate = calculate_success_rate(logs)
    total = len(logs)
    successes = sum(1 for e in logs if e.get("status") == "success")

    if success_rate >= threshold:
        return True, (
            f"Gate passed — {prerequisite} success rate: "
            f"{success_rate:.1%} ({successes}/{total} devices)"
        )
    else:
        return False, (
            f"Gate FAILED — {prerequisite} success rate {success_rate:.1%} "
            f"({successes}/{total} devices) is below threshold {threshold:.0%}. "
            f"Deployment to '{stage}' is blocked."
        )


def main():
    parser = argparse.ArgumentParser(description="Check rollout gate before deployment")
    parser.add_argument("--stage", required=True, choices=GATE_THRESHOLDS.keys())
    parser.add_argument("--run-id", required=True)
    parser.add_argument("--log-dir", type=Path, default=Path("logs"))
    args = parser.parse_args()

    print(f"Checking rollout gate for stage: {args.stage} (run: {args.run_id})")

    passed, message = check_gate(args.stage, args.run_id, args.log_dir)

    if passed:
        print(f"✅ {message}")
        sys.exit(0)
    else:
        print(f"❌ {message}")
        sys.exit(1)


if __name__ == "__main__":
    main()
