# Automated software verification

The workflow is `.github/workflows/ci.yml`, named **Build and Verify**. It runs
on pushes to `main`, pull requests targeting `main`, and manual dispatch.
Full verification passed in recorded runs
[47560723724](https://github.com/mosi1910/chacha20-cortex-m4-jasmin/actions/runs/47560723724)
and [47579907154](https://github.com/mosi1910/chacha20-cortex-m4-jasmin/actions/runs/47579907154).
The current source, EXP47 (v1.3.1), passed full verification in [run 49679466838](https://github.com/mosi1910/chacha20-cortex-m4-jasmin/actions/runs/49679466838), and EXP46 (v1.3.0) in [run 49671065801](https://github.com/mosi1910/chacha20-cortex-m4-jasmin/actions/runs/49671065801).
EXP23 also passed full verification in [run 48141526351](https://github.com/mosi1910/chacha20-cortex-m4-jasmin/actions/runs/48141526351) and [post-merge run 48155138101](https://github.com/mosi1910/chacha20-cortex-m4-jasmin/actions/runs/48155138101).
The live badge reports the workflow's current status, which may represent a
quick documentation run rather than a new full verification run.

## Quick documentation runs

A small `changes` job checks out the source and Git history, runs the CI-routing
unit tests, and examines the complete change set. When every changed path is
on the documentation/evidence allowlist in `tools/ci_paths.py`, it skips the
long `verification` job. No Nix environment, ARM build or native checker is
started for that case. The workflow itself still runs and records the decision.

The allowlist covers the known README/NOTICE files, Markdown under `docs/`,
saved text/JSON/checksum evidence, benchmark analysis data and the recorded
performance images/CSV. Code, workflows, Makefiles, checker configurations,
dependency pins and all unknown paths require full verification. Renames are
examined as old and new paths; the diff covers the whole push or the checked-out
PR merge result, not just the last commit. It uses local Git with NUL-delimited
names rather than a limited changed-file API listing.

Manual dispatch always requests full verification. Missing event data, missing
Git objects, invalid identities, empty diffs and classification errors also
request full verification. If the `changes` job fails or omits its output, the
verification condition attempts the full job unless the run was cancelled;
the failed routing job still leaves the overall workflow failed.

This uses a conditional job rather than skipping the workflow by path filters.
GitHub documents that [conditionally skipped jobs report success](https://docs.github.com/en/actions/how-tos/write-workflows/choose-when-workflows-run/control-jobs-with-conditions).
A skipped verification job is **not evidence of a new checker pass**. Repository
administrators choosing required checks should include the routing job as well
as full verification so routing failures are visible in their policy.

Run the routing tests locally with `make test-ci-routing`, without Nix or a
board. Routing has been checked with unit tests, temporary Git repositories and
hosted runs. Paths not explicitly allowlisted, including new benchmark
evidence directories, conservatively trigger full verification.

## Checks

When selected, the full Ubuntu 24.04 job prepares the course revision pinned in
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
Jasmin. The job has a 360-minute timeout, because the two safety ranges together can take more than three hours on the author's 12 GB VM, and limits Nix to two concurrent jobs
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
Concurrency is grouped by workflow, ref and commit SHA. A repeat run for the
same commit can replace an older one, but a later documentation-only push does
not cancel full verification already running for an earlier code commit.
Different code commits can therefore have independent full runs.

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

## Inspecting a run

After a push, inspect the run from the project directory:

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

Changes to the workflow and routing code require full verification. Later documentation-only pushes use the
quick path. There is no need to wait at the terminal while a full run proceeds;
`gh run view RUN_ID` can inspect it later. Manual dispatch from the Actions
page provides a full rerun even when only documentation has changed.
