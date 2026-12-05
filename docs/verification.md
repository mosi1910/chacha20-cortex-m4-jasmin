# Verification record

This page summarizes established results for the unchanged Jasmin source:

```text
SHA-256: d46a20458c9bad8b6509d0f8979a578d782199dbddfcd640a13c689623723e84
```

Native development used Kali, Jasmin 2025.06.3, ARM GCC 13.3, QEMU, OpenOCD and
an STM32F407G-DISC1. Hosted software checks used the pinned course environment
on GitHub Actions. Physical-board results were supplied by the author; no
physical board was operated by ChatGPT.

## Current results

| Property | Established result | Evidence and scope |
| --- | --- | --- |
| Compilation | Passed for `arm-m4` | [Clean-clone compilation](evidence/clean-clone/compile.txt) and hosted CI |
| Plain constant time | Passed under the existing annotations | [Checker log](evidence/clean-clone/check-ct.txt); [security model](security.md) |
| Course functional tests | QEMU and physical-board suites passed | [QEMU log](evidence/clean-clone/test-qemu.txt); board result recorded during development |
| Independent differential tests | All 708 cases passed under QEMU | [Log](evidence/extended/output.txt) and [report](evidence/extended/report.json) |
| Original memory-safety checks | Both entry points passed for lengths 1–256 | [Original checker log](evidence/clean-clone/check-safety.txt) |
| Extended memory-safety checks | Both entry points passed for lengths 0–1025 | [Extended report](evidence/extended-safety/report.json) and full per-entry logs |
| Hardware performance | Ten 100-call batches per operation completed | [Raw session](../benchmarks/raw/session-20261205-233724-3qyzPh/) and [summary](../benchmarks/analysis/summary.csv) |
| Hosted full verification | All configured checks passed | [Recorded run 47579907154](https://github.com/mosi1910/chacha20-cortex-m4-jasmin/actions/runs/47579907154) |

## Correctness and information flow

The course suites passed the quarterround RFC vector and 100 randomized cases,
ten randomized column and ten randomized diagonal tests, a block RFC vector
and 100 randomized blocks, key/IV setup, 64/128/192/256-byte component tests,
and 100 tests each for 64-byte and 140-byte streams. The QEMU and board suites
were also rerun successfully in a separate checkout with the original course
Makefile, C firmware and tests.

The extended suite compares the real exported ARM routines with OpenSSL.
Its 708 cases include boundary lengths 0–1025, output offsets 0–3, guard bytes,
key/nonce integrity, component state and counter updates, RFC data and seeded
random cases. See [coverage and reference mapping](../tests/README.md).
These tests provide functional evidence, not an exhaustive algorithm proof.

Plain `jasmin-ct` checks a separate property: secret-dependent control flow and
addresses under the existing information-flow contracts. It does not establish
power/EM or fault resistance. Source changes require renewed validation.

## Memory safety

Both `crypto_stream_chacha20_ietf` and `test_chacha20_encrypt_bytes` returned
an explicit `No Safety Violation` result with exit status zero over 0–1025.
The supplied 1–256 configurations remain unchanged and also passed.
The wider analysis uses separate [configurations](../verification/README.md).

Results depend on the checker model, configured ranges and
[caller preconditions](security.md#caller-preconditions). They do not prove
that arbitrary C pointers refer to allocated storage or establish safety for
every possible 32-bit length. The experimental-ARM and unused-`msg_ptr`
warnings were nonfatal. A possible safety violation is an obligation to
investigate, not automatically a demonstrated vulnerability.

## Hardware performance

At measured repository commit
`d6f2cbe8294d251f7bed6d3cfc2e0a95c39f86ee`, ten consecutive runs used one
flashed firmware image and the source hash above. Each operation has ten
100-call batch totals. For 1024 bytes:

| Statistic | Cycles/call |
| --- | ---: |
| Mean | 24,860.598 |
| Median | 24,860.52 |
| Sample standard deviation | 0.164506 |
| Minimum batch average | 24,860.52 |
| Maximum batch average | 24,860.92 |

Every recorded batch average is below the 25,000-cycle target. Individual-call
worst-case timing, stack usage and an unaligned-output timing bound were not
measured. The benchmark uses aligned output and a fixed key/nonce. Timing
does not check output correctness; the extended functional suite independently
covers the 1024-byte length.

The source, assembly, ELF and binary hashes in the supplied archive matched
their manifest. The source matched the software-validated baseline. Harness
hashes matched the pinned course files and documented benchmark transformations.
See [benchmark methodology](../benchmarks/README.md) for public evidence,
regeneration, whole-firmware section sizes and retained archive details.
The earlier [single-run CSV](../benchmarks/results.csv) is historical data;
it is not an extra sample in this ten-run session.

## Hosted CI and board preparation

Recorded full CI successes include
[47560723724](https://github.com/mosi1910/chacha20-cortex-m4-jasmin/actions/runs/47560723724)
and [47579907154](https://github.com/mosi1910/chacha20-cortex-m4-jasmin/actions/runs/47579907154).
They cover compilation, plain CT, course reference tests, both QEMU suites
and both safety ranges. Hardware tests and timings are separate.
Check the Actions page for later results; these links identify specific runs.

The new documentation-only CI routing has local unit and Git-fixture checks;
its first hosted execution is a separate validation step. A quick successful
documentation run means the existing source was unchanged, not that every
native checker ran again. See [CI behavior](ci.md).

The board library was prepared manually before the ten-run timing session.
The project's later `make prepare-board PLATFORM=stm32f4discovery` wrapper
also completed successfully on the author's machine without flashing. That
build-only run reused the prepared library; it was not another measurement
or a fresh-checkout board test. See [hardware build notes](hardware-build.md).

## Validation milestones

- **2026-12-05, clean clone:** compilation, plain CT, course reference tests,
  QEMU and both original 1–256 safety checks passed through the standalone
  project wrappers. [Logs and tested commit](evidence/clean-clone/).
- **2026-12-05, extended correctness:** all 708 compiled-ARM cases passed with
  exit status zero. [Evidence](evidence/extended/).
- **2026-12-05, extended safety:** both entry points passed for 0–1025 with
  unchanged Jasmin and original configurations. [Evidence](evidence/extended-safety/).
- **Repeated hardware session:** ten complete runs tied to one source and
  firmware identity; see the session metadata for the measured commit.

Earlier setup-stage statements that the wrappers or wider interval had not
been run are superseded by these records. Recorded results remain tied to
their inputs; documentation cleanup does not create new checker evidence.
