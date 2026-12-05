# Automated software verification

The workflow is `.github/workflows/ci.yml`, named **Build and Verify**. It runs
on pushes to `main`, pull requests targeting `main`, and manual dispatch. The
first hosted execution must pass before CI is described as validated or a
passing badge is added to the README.

## Checks

The single Ubuntu 24.04 job prepares the course revision pinned in
`toolchain.json`, enters its locked Nix environment, and runs:

1. `make compile`
2. `make check-ct`
3. `make test-reference` (the course Python model)
4. `make test-qemu` (the compiled course firmware)
5. `make test-extended-qemu` (708 compiled-ARM differential cases by default)
6. `make check-safety` (original configurations, lengths 1–256)
7. `make check-safety-extended` (separate configurations, lengths 0–1025)

OpenSSL is installed on the host as the required independent reference. Its
version is recorded, and its bounded IV mapping must pass the RFC self-test.
The host package version is not pinned by the course flake. The ARM compiler,
Jasmin, QEMU, and course Python environment come from that flake and lock file.

The first toolchain realization may download many dependencies and build
Jasmin. The job has a 90-minute timeout and limits Nix to two concurrent jobs
and two build cores. There is no project-managed writable binary cache or
shared cache configured here. Normal Nix substitution behavior still applies.
The action installer pins Nix through its own pinned release; this can differ
from the Nix executable used on the author's Kali machine.

GitHub runs Bash steps with failure and pipeline checking enabled when
`shell: bash` is explicit. Commands inside `nix develop` additionally use
`bash -euo pipefail`. A failing Make command therefore remains a failed step
even when its output is piped through `tee`. No verification step uses
`continue-on-error`; subsequent checks normally stop after a failure.

## Workflow permissions and dependencies

The workflow grants only `contents: read`. Checkout does not persist Git
credentials. It uses ordinary `pull_request`, not a privileged
`pull_request_target` workflow, and references no user-provided secrets.
The Nix installation action receives the job's read-only GitHub token for
GitHub fetches; it is not included in the collected artifact paths.
New runs cancel older runs of this workflow for the same ref.

External actions are pinned to full published release commit IDs:

| Action | Release | Commit |
| --- | --- | --- |
| `actions/checkout` | v7.0.1 | `3d3c42e5aac5ba805825da76410c181273ba90b1` |
| `cachix/install-nix-action` | v32.1.0 | `382a9ed9481c7c1f94f68b72ef105b3417c73877` |
| `actions/upload-artifact` | v7.0.2 | `cf430e030ddbb5b0abf93d22962f4752f3646cd9` |

These IDs were resolved from the publishers' release and commit pages. Pinning
identifies an action revision; it does not claim that its entire implementation
or every transitive dependency has received a security audit. The Ubuntu image
and host OpenSSL can receive updates; this is not a claim that the entire VM
image is immutable.

## Logs and artifacts

After ordinary success or failure, collection and upload steps are attempted.
Artifacts are named `verification-<run-id>-<attempt>` and retained for 14 days.
They include newly produced logs and reports, source identity, workflow-run
metadata, and available ARM firmware/assembly. If an earlier check failed,
missing reports are left missing instead of fabricated as successes. Cancelled
or timed-out jobs may not produce a complete artifact.

Only selected paths are collected. The workflow does not upload the entire
workspace, dependency checkout, environment, Nix configuration, or Git
credentials. The ordinary `ci-artifacts/` staging directory avoids the artifact
action's default exclusion of hidden directories such as `.logs`.

The Actions UI is the authority for overall job success. An individual report
can pass while a later check fails. For pull requests, checkout normally tests
the merge ref; `logs/commit.txt` records the actual checkout commit. Workflow
event metadata is separately recorded in `run.json`.

## First execution

Commit and push the workflow, then inspect the run from the project directory:

```bash
gh run list --workflow ci.yml --branch main --limit 3
```

Use the displayed run ID:

```bash
gh run watch RUN_ID --exit-status
gh run view RUN_ID --log-failed
```

`RUN_ID` is replaced with the real ID from the listing. The second command is
useful if the run fails. Do not mask failures or weaken checker configurations
to obtain a green badge. Investigate the failing step and preserve its log.

No physical board, flashing, or hardware timing is part of this workflow.
