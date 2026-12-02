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

## Approved continuation: source-only input closure

Owner approval: 2026-12-02; scope is the final section of `SPEC.md`.

1. Trace private-image coupling from preparation through every generated-header
   consumer; identify a complete existing opt-out or a testable proposed seam.
2. Resolve the kernel dependency order, source pins, SDK/KDK layout assumptions
   and licensing. Inspect firmware/test fixtures separately from the kernel path.
3. Verify source citations and unchanged upstream state; publish the findings
   and one bounded next proposal. Do not execute a build or change Actions.

No source/binary substitution is treated as acceptance. Unresolved version,
licence and private-input questions remain explicit blockers.

## Approved implementation: kernel-only preparer

Owner approved implementation and conditional necessary flashing, with no spending.
Immediate scope is the final section of `SPEC.md`, not a handset experiment.

1. Implement strict source transformations with RED/GREEN tests.
2. Add a fail-closed local preparer: validate inputs/profile/output, prepare only
   a new isolated tree, retain provenance and reject stale/partial output reuse.
3. Exercise the real 59-patch XNU preparation and actual-source preprocessor-edge
   checks where host tools permit. Keep full SDK/KDK compilation/link BLOCKED.
4. Review, publish and read back code/evidence. Do not alter the metadata workflow,
   spend money or write a phone with an unvalidated artifact.
