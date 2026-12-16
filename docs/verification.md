# Verification record

Current EXP47 (v1.3.1) source SHA-256:

```text
e4e3fd04aaf3fdaf2aceb277ff4ef0e9aeb82873a1ba746912e0c644050ec522
```

Native development used Kali, Jasmin 2025.06.3, ARM GCC 13.3, QEMU, OpenOCD and STM32F407G-DISC1. Hosted software checks use the pinned course environment. Physical-board evidence was supplied by the author.

## Current EXP47 results

| Property | Result | Evidence |
| --- | --- | --- |
| Compilation and plain constant time | Passed | [Compile](evidence/exp47/compile.txt), [CT log](evidence/exp47/check-ct.txt) |
| Course correctness | Passed in QEMU and on the board | [Reference model](evidence/exp47/test-reference.txt), [QEMU](evidence/exp47/test-qemu.txt), [board](evidence/exp47/test-board.txt) |
| Differential tests | All 708 passed under QEMU | [OpenSSL comparison](evidence/exp47/test-extended-qemu.txt) |
| Hardware boundary correctness | 72 of 72 passed in four of six runs, including all three on an idle host, [see note](#failed-cases-in-the-board-boundary-runs) | [All runs and control runs](evidence/exp47/board-boundaries.txt) |
| Original memory safety | Both entry points passed, 1–256 | [Checker log](evidence/exp47/check-safety.txt) |
| Extended memory safety | Both entry points passed, 0–1025 | [Checker log](evidence/exp47/check-safety-extended.txt), [report](evidence/exp47/extended-safety/report.json) |
| Hardware performance | 13,200.53 cycles per aligned 1,024-byte call in two separately flashed 100-call batches | [Benchmark log](evidence/exp47/benchmark.txt) |
| Other lengths and offsets | 15 lengths at offsets 0 and 1, compared with v1.2.0 and v1.3.0 | [Cycle-counter measurements](evidence/exp47/lengths-and-offsets.txt) |

## Previous EXP46 (v1.3.0) results

| Property | Result | Evidence |
| --- | --- | --- |
| Compilation and plain constant time | Passed | [Compile](evidence/exp46/compile.txt), [CT log](evidence/exp46/check-ct.txt) |
| Course correctness | Passed in QEMU and on the board | [Reference model](evidence/exp46/test-reference.txt), [QEMU](evidence/exp46/test-qemu.txt), [board](evidence/exp46/test-board.txt) |
| Differential tests | All 708 passed under QEMU | [OpenSSL comparison](evidence/exp46/test-extended-qemu.txt) |
| Hardware boundary correctness | All 72 passed in three of six runs; one damaged serial answer in each of the others | [All runs and control runs](evidence/exp46/board-boundaries.txt) |
| Original memory safety | Both entry points passed, 1–256 | [Checker log](evidence/exp46/check-safety.txt) |
| Extended memory safety | Both entry points passed, 0–1025 | [Checker log](evidence/exp46/check-safety-extended.txt), [report](evidence/exp46/extended-safety/report.json) |
| Hardware performance | 13,204.53 cycles per aligned 1,024-byte call in two separately flashed 100-call batches | [Benchmark log](evidence/exp46/benchmark.txt), [v1.2.0 in the same session](evidence/exp46/benchmark-exp34p.txt) |
| Other lengths and offsets | 15 lengths at offsets 0 and 1, compared with v1.2.0 | [Cycle-counter measurements](evidence/exp46/lengths-and-offsets.txt) |

### Failed cases in the board boundary runs

For EXP47, runs 1 and 3 had five failed cases each. They shared the host
computer with the safety analyses. Run 2 and all three runs on an idle host
passed completely.

The board sends each answer as text over a serial adapter, and the adapter
sometimes drops characters. To separate this from a wrong keystream, the 72
cases were run again in three rounds that alternated v1.2.0, v1.3.0 and a draft
of v1.3.1 ([log](evidence/exp46/board-boundaries.txt)). For every failed case the received text was compared with the
expected text: it was always the correct keystream with characters missing,
and the same case passed when asked again. v1.2.0 was affected in the same way.
The QEMU suite, which has no serial adapter, passes all of these lengths and
offsets.

## Previous EXP34_P (v1.2.0) results

| Property | Result | Evidence |
| --- | --- | --- |
| Compilation and plain constant time | Passed | [Compile](evidence/exp34p/compile.txt), [CT log](evidence/exp34p/check-ct.txt) |
| Course correctness | Passed in QEMU | [Reference model](evidence/exp34p/test-reference.txt), [QEMU](evidence/exp34p/test-qemu.txt) |
| Differential tests | All 708 passed under QEMU | [OpenSSL comparison](evidence/exp34p/test-extended-qemu.txt) |
| Hardware boundary correctness | All 72 passed | [Lengths 1023–1025, offsets 0–3, both entry points, three keys](evidence/exp34p/board-boundaries-excerpt.txt) |
| Original memory safety | Both entry points passed, 1–256 | [Checker log](evidence/exp34p/check-safety.txt) |
| Extended memory safety | Both entry points passed, 0–1025 | [Checker log](evidence/exp34p/check-safety-extended.txt), [report](evidence/exp34p/extended-safety/report.json) |
| Hardware performance | 13,981.52 cycles per aligned 1,024-byte call, one 100-call batch | [Benchmark excerpt](evidence/exp34p/benchmark-1024-excerpt.txt) |

The software logs come from one complete rerun of the exact source on the author's Kali machine. The hardware results are transcriptions of the recorded terminal output; the full board logs were not retained. The course board correctness suite and other benchmark lengths were not rerun for EXP34_P.

A variant that did not complete safety analysis is documented in [experimental/exp38](../experimental/exp38/README.md).

## Previous EXP23 (v1.1.0) results

| Property | Result | Evidence |
| --- | --- | --- |
| Compilation and plain constant time | Passed | [Full post-merge CI](https://github.com/mosi1910/chacha20-cortex-m4-jasmin/actions/runs/48155138101), [CT log](evidence/exp23/ct.txt) |
| Course correctness | Passed in QEMU and on hardware | [QEMU](evidence/exp23/qemu.txt), [board](evidence/exp23/EXP23-board-correctness.txt) |
| Differential tests | All 708 passed under QEMU | [OpenSSL comparison](evidence/exp23/test-extended-qemu.txt) |
| Hardware boundary correctness | All 24 passed | [Lengths 1023–1025, offsets 0–3, both streaming entry points](evidence/exp23/EXP23-board-boundaries-38400.txt) |
| Original memory safety | Both entry points passed, 1–256 | [Checker log](evidence/exp23/check-safety-1-256.txt) |
| Extended memory safety | Both entry points passed, 0–1025 | [Checker log](evidence/exp23/check-safety-extended.txt) |
| Hardware performance | Ten 100-call batches per operation; all 1024-byte averages below 20,000 cycles | [Repeated results](../benchmarks/exp23/README.md) |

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

## EXP23 (v1.1.0) repeated hardware performance

| Statistic, 1024 B | Cycles/call |
| --- | ---: |
| Mean | 19,900.606 |
| Median | 19,900.53 |
| Sample standard deviation | 0.160222 |
| Minimum batch average | 19,900.53 |
| Maximum batch average | 19,900.91 |

The repeated session records repository commit `008b68132e72466dbae0d280f55a7ce4b3513a81` and the EXP23 source checksum. Its archive does not contain firmware hashes, compiler logs, harness hashes or worktree status. The earlier A/B/A benchmark is preserved separately in [EXP23 evidence](evidence/exp23/). The 1024-byte timing applies to aligned output only and does not establish an individual-call worst-case bound. Stack usage was not measured.

## Historical v1.0.0 hardware performance

At measured repository commit
`d6f2cbe8294d251f7bed6d3cfc2e0a95c39f86ee`, ten consecutive runs used one
flashed firmware image and the historical source hash `d46a20458c9bad8b6509d0f8979a578d782199dbddfcd640a13c689623723e84`. Each operation has ten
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

The current source, EXP47 (v1.3.1), passed full verification in [run 49679466838](https://github.com/mosi1910/chacha20-cortex-m4-jasmin/actions/runs/49679466838), and EXP46 (v1.3.0) in [run 49671065801](https://github.com/mosi1910/chacha20-cortex-m4-jasmin/actions/runs/49671065801). EXP23 full verification passed in [run 48141526351](https://github.com/mosi1910/chacha20-cortex-m4-jasmin/actions/runs/48141526351) and [post-merge run 48155138101](https://github.com/mosi1910/chacha20-cortex-m4-jasmin/actions/runs/48155138101). Full CI covers compilation, plain CT, reference tests, both QEMU suites and both safety ranges. Hardware tests and timings are separate. A successful documentation-only run is not a fresh native checker pass; see [CI behavior](ci.md) and [hardware build notes](hardware-build.md).

## Historical validation milestones

- [Clean clone](evidence/clean-clone/), [extended correctness](evidence/extended/) and [extended safety](evidence/extended-safety/) cover the first published source, SHA-256 `d46a20458c9bad8b6509d0f8979a578d782199dbddfcd640a13c689623723e84`.
- [EXP23 evidence](evidence/exp23/) covers the optimized source and its boundary tests and A/B/A measurement.
- [EXP34_P evidence](evidence/exp34p/) covers the v1.2.0 source.
- [EXP46 evidence](evidence/exp46/) covers the v1.3.0 source.
- [EXP47 evidence](evidence/exp47/) covers the v1.3.1 source.
- [Repeated EXP23 results](../benchmarks/exp23/README.md) cover ten further 100-call batches per operation.

Recorded results remain tied to their inputs; documentation cleanup does not create new checker evidence.
