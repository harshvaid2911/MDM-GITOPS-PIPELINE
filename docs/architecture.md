# Architecture

## Overview

This pipeline treats MDM configuration as production infrastructure — versioned, reviewed, tested, and deployed automatically. No manual console changes.

## Flow

```
Engineer opens PR with config change
        ↓
GitHub Actions runs validation (lint, schema check, dry-run)
        ↓
PR reviewed and merged to main
        ↓
Jenkins / GitHub Actions triggers Ansible playbook
        ↓
Ansible calls MDM API (JumpCloud or Kandji)
        ↓
Changes pushed to target device ring
        ↓
Structured JSON logs written per device
        ↓
Rollout gate checks success rate
        ↓
Auto-promote to next ring (if gate passes) or pause + alert
```

## MDM Platform Integration

### Kandji
- Used for macOS fleet management (primary platform post-migration)
- Blueprint-based config model — each blueprint is a versioned collection of policies
- API used for: blueprint assignment, device commands, compliance checks
- Zero-touch enrollment via ADE (Apple Device Enrollment)

### JumpCloud
- Used pre-migration and for Windows device management
- Policy group model — devices assigned to groups, groups receive policies
- API used for: group membership, policy push, system inventory
- Being phased out in favour of Kandji for macOS

## Migration: JumpCloud → Kandji

The pipeline supports running both platforms simultaneously during migration:
- New macOS enrollments go directly to Kandji
- Existing JumpCloud-managed macOS devices migrated in cohorts
- Windows devices remain on JumpCloud (Kandji is macOS-only)
- Parallel logging allows comparison of deployment success rates across platforms

## Phased Rollout Design

Rollouts follow a ring model to catch issues before they reach the full fleet:

| Ring | Size | Gate threshold | Approvals |
|------|------|----------------|-----------|
| Pilot | ~5% (IT team) | None | Manual gate |
| Ring 1 | ~25% | 95% pilot success | Auto |
| Ring 2 | ~75% | 95% ring1 success | Auto |
| Full | 100% | 95% ring2 success | Auto |

The gate check script reads JSON logs from the prior stage and blocks promotion if success rate is below threshold.

## Logging and Auditability

Every MDM action produces a structured JSON log entry with:
- Device ID, platform, stage, action taken
- HTTP response status from MDM API
- Success/failure status
- Failure reason (when applicable) — every failure is attributable
- Duration in milliseconds

Logs are written locally and ingested into an internal dashboard for operational visibility.
