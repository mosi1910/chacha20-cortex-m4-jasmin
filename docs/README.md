# Documentation and repository guide

Start with the [project README](../README.md) for the API, measured performance
and build commands. This index explains where the supporting material lives.

## Engineering notes

| Document | Contents |
| --- | --- |
| [Implementation](implementation.md) | State layout, register lifetimes, ARM instructions and optimization sequence |
| [Security model](security.md) | Secret/public inputs, caller preconditions, counter limits and side-channel scope |
| [Verification record](verification.md) | Current established results, evidence locations and historical milestones |
| [Reproduction](reproduction.md) | Pinned dependency setup, harness modes and original-harness commands |
| [CI](ci.md) | Quick documentation checks, full verification, permissions and artifacts |
| [Hardware builds](hardware-build.md) | libopencm3 preparation, platform mapping and flashing commands |
| [Extended correctness](../tests/README.md) | 708-case OpenSSL differential suite and its separate QEMU firmware |
| [Safety configurations](../verification/README.md) | Extended 0–1025 analysis and failure handling |
| [Benchmarks](../benchmarks/README.md) | Historical and current ten-run measurements, raw logs and methodology |
| [EXP23 optimization history](optimization-history.md) | Successful milestones, rejected experiments and final A/B/A comparison |
| [Releases](releases/README.md) | Snapshot notes and the full-CI requirement for publication |

## Directory roles

| Location | Role |
| --- | --- |
| `src/` | The measured and checked Jasmin implementation |
| `tests/` | Extended correctness runner and test-only C firmware |
| `verification/` | Additional safety-checker configurations |
| `tools/` | Dependency preparation, analysis and CI routing; host tests in `tools/tests/` |
| `benchmarks/raw/` | Historical v1.0.0 hardware logs and provenance metadata |
| `benchmarks/exp23/` | v1.1.0 (EXP23) repeated logs, statistics and comparison chart |
| `experimental/exp38/` | Faster variant whose safety analysis did not complete; not the verified source |
| `benchmarks/analysis/` | Statistics regenerated from those recorded logs |
| `docs/evidence/` | Saved software-check logs and reports |
| `.github/workflows/` | Hosted verification workflow |

Generated dependencies, build outputs and local execution logs are ignored by
Git. Run commands from the repository root unless a document says otherwise.
The original course harness is fetched at the revision in
[toolchain.json](../toolchain.json), rather than copied into these directories.

## Reading the evidence

The current checked EXP34_P (v1.2.0) source SHA-256 is
`57a689acca902570ef0fea5fa5a753163a1cf7dd2731da296a4e897e5f8e9a06`. The v1.1.0 (EXP23) source SHA-256 is `15bd8db6c8f8cefc278b8053320a680badf5093fa9c8f9141e0c18a74e5aca29`. The historical v1.0.0 source SHA-256 is
`d46a20458c9bad8b6509d0f8979a578d782199dbddfcd640a13c689623723e84`.
Compare source and configuration hashes when relating results across commits;
a documentation-only commit need not produce a new firmware measurement.

[EXP34_P verification logs](evidence/exp34p/) document the current source. [EXP23 logs](evidence/exp23/) and [repeated hardware measurements](../benchmarks/exp23/README.md) document v1.1.0.
Historical [clean-clone logs](evidence/clean-clone/),
[extended correctness evidence](evidence/extended/) and
[extended safety evidence](evidence/extended-safety/) cover separate checks.
[Historical benchmark provenance](../benchmarks/raw/session-20261205-233724-3qyzPh/session.json)
identifies the measured source, firmware, harness and repository revision.
These are recorded results with stated scope, not signed attestations or an
unrestricted security guarantee.
