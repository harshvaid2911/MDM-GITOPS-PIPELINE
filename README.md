# MDM GitOps Pipeline

A GitOps-driven endpoint management pipeline that treats device fleet configuration as code. Config changes go through Git, get validated, and are pushed to MDM platforms (JumpCloud, Kandji) via their APIs — no manual console clicks.

Built to manage 400+ macOS and Windows devices with full deployment auditability, phased rollouts, and structured JSON logging.

---

## Architecture

```
GitHub (config changes) 
    ↓ Pull Request + Review
Jenkins / GitHub Actions (CI/CD trigger)
    ↓ Runs Ansible playbooks
MDM APIs (JumpCloud / Kandji)
    ↓ Pushes config to device fleet
Structured JSON Logs → Internal Dashboard
```

---

## How It Works

1. Engineer opens a PR with a config change (policy update, software deployment, patch rollout)
2. CI pipeline runs validation checks — linting, dry-run, schema checks
3. On merge, Jenkins or GitHub Actions triggers the Ansible playbook
4. Ansible calls the MDM API to push the change to the target device group
5. Every action is logged as structured JSON — device ID, action taken, status, timestamp, reason for failure if applicable
6. Phased rollout: pilot group → staging ring → full fleet, with manual gate between stages

---

## Repo Structure

```
mdm-gitops-pipeline/
├── ansible/
│   ├── inventory/              # Device group definitions
│   ├── group_vars/             # Per-group config variables
│   └── roles/
│       ├── mdm_push/           # Core MDM API push logic
│       └── logging/            # Structured JSON logging
├── configs/
│   ├── jumpcloud/              # JumpCloud policy configs (demo)
│   └── kandji/                 # Kandji blueprint configs (demo)
├── scripts/
│   ├── validate_config.py      # Pre-deploy config validation
│   ├── rollout_gates.py        # Phased rollout gate checks
│   └── report_generator.py     # Deployment report builder
├── .github/
│   └── workflows/
│       ├── validate.yml        # PR validation pipeline
│       └── deploy.yml          # Deploy on merge to main
├── Jenkinsfile                 # Jenkins pipeline definition
└── docs/
    ├── architecture.md         # Full system design
    ├── rollout-strategy.md     # How phased rollouts work
    └── logging-schema.md       # JSON log format spec
```

---

## Phased Rollout Strategy

All deployments follow a ring-based rollout to catch issues before they hit the full fleet:

| Stage | Target | Gate |
|-------|--------|------|
| Pilot | 5% of fleet (IT team devices) | Manual approval |
| Ring 1 | 25% of fleet | Auto if pilot success rate > 95% |
| Ring 2 | 75% of fleet | Auto if Ring 1 success rate > 95% |
| Full | 100% of fleet | Auto if Ring 2 success rate > 95% |

If success rate drops below threshold at any stage, the rollout pauses automatically and an alert is triggered.

---

## Logging Format

Every MDM action produces a structured JSON log entry:

```json
{
  "timestamp": "2025-01-15T10:23:45Z",
  "pipeline_run_id": "run-20250115-001",
  "device_id": "device-abc123",
  "device_group": "ring-1",
  "platform": "macOS",
  "action": "policy_push",
  "policy_name": "filevault-enforcement",
  "mdm_platform": "kandji",
  "status": "success",
  "duration_ms": 342,
  "failure_reason": null
}
```

Failed deployments include a `failure_reason` field so every failure is attributable without manual investigation.

---

## Supported MDM Platforms

- **JumpCloud** — device groups, policy push, software deployment
- **Kandji** — blueprints, library items, device commands

Migration path from JumpCloud to Kandji is documented in `docs/architecture.md`.

---

## Security Tooling Deployments

This pipeline has been used to deploy and manage:
- SentinelOne (S1) — EDR
- Netskope — CASB / web filtering
- GlobalProtect — VPN
- Twingate — zero trust network access
- Custom security baseline enforcement scripts

All deployments staged, logged, and auditable.

---

## Prerequisites

```bash
pip install ansible requests python-dotenv
```

Set environment variables:
```bash
JUMPCLOUD_API_KEY=your_key_here
KANDJI_API_TOKEN=your_token_here
KANDJI_SUBDOMAIN=your_subdomain
```

---

## Running Locally (Demo Mode)

```bash
# Validate configs without pushing
python scripts/validate_config.py --dry-run

# Run pilot rollout (demo mode — no real API calls)
ansible-playbook ansible/roles/mdm_push/tasks/main.yml \
  -i ansible/inventory/pilot.yml \
  --extra-vars "dry_run=true mdm_platform=kandji"
```
