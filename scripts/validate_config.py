#!/usr/bin/env python3
"""
Config validation script — runs before any MDM push.
Validates schema, required fields, and platform-specific constraints.
"""

import argparse
import json
import sys
import os
from pathlib import Path

KANDJI_REQUIRED_FIELDS = ["blueprint_id", "device_group", "rollout_stage"]
JUMPCLOUD_REQUIRED_FIELDS = ["group_id", "policy_name", "rollout_stage"]

VALID_STAGES = ["pilot", "ring1", "ring2", "full"]
VALID_PLATFORMS = ["kandji", "jumpcloud"]


def validate_kandji_config(config_dir: Path) -> list[str]:
    errors = []
    for config_file in config_dir.glob("*.json"):
        with open(config_file) as f:
            try:
                config = json.load(f)
            except json.JSONDecodeError as e:
                errors.append(f"{config_file.name}: Invalid JSON — {e}")
                continue

        for field in KANDJI_REQUIRED_FIELDS:
            if field not in config:
                errors.append(f"{config_file.name}: Missing required field '{field}'")

        if config.get("rollout_stage") not in VALID_STAGES:
            errors.append(f"{config_file.name}: Invalid rollout_stage '{config.get('rollout_stage')}'. Must be one of {VALID_STAGES}")

    return errors


def validate_jumpcloud_config(config_dir: Path) -> list[str]:
    errors = []
    for config_file in config_dir.glob("*.json"):
        with open(config_file) as f:
            try:
                config = json.load(f)
            except json.JSONDecodeError as e:
                errors.append(f"{config_file.name}: Invalid JSON — {e}")
                continue

        for field in JUMPCLOUD_REQUIRED_FIELDS:
            if field not in config:
                errors.append(f"{config_file.name}: Missing required field '{field}'")

        if config.get("rollout_stage") not in VALID_STAGES:
            errors.append(f"{config_file.name}: Invalid rollout_stage '{config.get('rollout_stage')}'. Must be one of {VALID_STAGES}")

    return errors


def main():
    parser = argparse.ArgumentParser(description="Validate MDM configs before deployment")
    parser.add_argument("--platform", choices=VALID_PLATFORMS, required=True)
    parser.add_argument("--config-dir", type=Path, default=None)
    parser.add_argument("--stage", choices=VALID_STAGES, default=None)
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    config_dir = args.config_dir or Path(f"configs/{args.platform}")

    if not config_dir.exists():
        print(f"Config directory not found: {config_dir}")
        sys.exit(1)

    print(f"Validating {args.platform} configs in {config_dir}...")

    if args.platform == "kandji":
        errors = validate_kandji_config(config_dir)
    else:
        errors = validate_jumpcloud_config(config_dir)

    if errors:
        print(f"\n❌ Validation failed with {len(errors)} error(s):")
        for error in errors:
            print(f"  - {error}")
        sys.exit(1)

    config_count = len(list(config_dir.glob("*.json")))
    print(f"✅ Validation passed — {config_count} config(s) validated for {args.platform}")

    if args.dry_run:
        print(f"Dry run — no changes will be pushed to {args.platform}")


if __name__ == "__main__":
    main()
