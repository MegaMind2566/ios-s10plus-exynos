# Plan: source reproducibility and connection readiness audit

Approved scope: `SPEC.md`, owner confirmation on 2026-12-02.
Task checklist: [todo.md](todo.md).

## Order and dependencies

1. Inspect the pinned S10+ checkout, build inputs, licences and referenced paths.
2. Independently query host tools, USB detection and ADB transport; read only
   allowlisted model/layout facts if exactly one shell-capable device is found.
3. Assess ARM64e/display/security contracts against the available source and
   document a go/no-go result using the findings from 1 and 2.
4. Review the public evidence for accuracy/privacy, then commit and push.

No production build/flash pipeline is run. Selected host-only tests may run
reviewed preparation code on synthetic temporary fixtures, never a real Mu tree
or a phone. Source and filesystem/process effects must be reviewed first.
No code is imported into this repository from the audit checkouts.

## Checkpoints and risks

- Stop device inspection if transport/model identity is ambiguous.
- Stop before any device write, filesystem mount, reboot or driver change.
- A missing dependency is a build blocker, not proof the upstream report is false.
- A source path or host test does not establish runtime on this handset.
- Report unclear upstream licensing before choosing code reuse.
- Ignore raw upstream checkouts and captures; publish only reviewed summaries.

## Deliverables

- `docs/development.md`: dependency audit, reproducibility assessment and next step.
- `docs/evidence/2026-12-02-audit.md`: compact observed results and test limits.
- Updated README status with no implied kernel build or iOS execution.

## Approved continuation: macOS metadata preflight

Owner approval: 2026-12-02; the initial audit tasks above remain historical.

1. Add failing standard-library tests, then the bounded metadata collector.
2. Add a manual-only, read-permission workflow; validate its syntax and safety
   boundaries locally before publishing.
3. Dispatch one run, wait for its completion and inspect the source-linked
   result. Record sanitized evidence without committing raw logs.

Scope is the approved extension in `SPEC.md`. No package/binary input downloads,
builds, artifact uploads or phone operations. Missing build dependencies remain
blocked even if the core host metadata preflight succeeds.
