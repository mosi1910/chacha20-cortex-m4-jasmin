# Verification record

The author ran the native checks on Kali with Jasmin 2025.06.3, ARM GCC 13.3,
QEMU, OpenOCD, and an STM32F407G-DISC1. Results below were supplied during
development. No physical board was operated by ChatGPT.

## Correctness and information flow

- Plain `jasmin-ct --arch=arm-m4 src/chacha20.jazz`: passed.
- Quarterround RFC vector and 100 randomized cases: passed.
- Ten randomized column and ten randomized diagonal tests: passed.
- ChaCha20 block RFC vector and 100 randomized cases: passed.
- Key setup, IV setup, and 64/128/192/256-byte component tests: passed.
- One hundred 64-byte and one hundred 140-byte stream tests: passed.
- QEMU and physical-board suites were rerun successfully in a separate
  checkout with the original course Makefile, C firmware, and tests.

## Memory safety

Both original safety configurations returned `No Safety Violation`:

| Entry point | Configured public input |
| --- | --- |
| `crypto_stream_chacha20_ietf` | `ct_len` in 1–256 |
| `test_chacha20_encrypt_bytes` | `msg_len` in 1–256 |

This result was also rerun successfully in the original-harness checkout.
It does not cover zero-length or 1024-byte calls. The experimental-ARM and
unused-`msg_ptr` compiler warnings were nonfatal.

## Timing

[results.csv](../benchmarks/results.csv) transcribes the final reported
100-call run. It is structured data derived from terminal output, not a
raw instrument log. The 1024-byte measurement is 139.48 cycles below the
25,000-cycle target. Individual-call worst-case timing was not measured.

The benchmark uses a fixed key/nonce and an aligned output buffer. It neither
compares the output for 1024 bytes nor establishes an unaligned-output timing
bound. Earlier repeated measurements used an older source revision.

## Source identity and new packaging

The initial implementation in this repository was copied unchanged from the
last safety-friendly development version. Its SHA-256 is recorded in
[toolchain.json](../toolchain.json). Before publishing, compare it with the
verified source on the author's machine if that file has been edited since.

The standalone repository adds documentation and harness-preparation tooling.
The new tooling is checked with local source fixtures, idempotency checks, and
Python syntax checks. Fetching the real pinned checkout and running the entire
native toolchain through these wrappers remain separate reproduction steps;
the recorded native successes are not represented as executions of these new
wrappers. No passing CI badge is asserted.

## Clean-clone validation — 2026-12-05

The standalone repository was cloned into a new directory and its pinned
environment prepared successfully. The project Makefile targets for compilation,
plain constant-time checking, reference tests, QEMU correctness tests, and both
memory-safety checks all completed successfully.

The safety configurations remain restricted to lengths 1–256 bytes.
This run did not include physical-board tests or new timing measurements.
It supersedes the earlier statement that the software validation wrappers
had not been run through the native toolchain.

Logs, the tested repository commit, and the source checksum are preserved
under `docs/evidence/clean-clone/`.

## Extended correctness validation — 2026-12-05

All 708 extended correctness cases passed against the compiled ARM
implementation under QEMU, with exit status zero.

Coverage includes boundary lengths from 0 through 1025 bytes, destination
offsets 0–3, guard bytes, key/nonce integrity, component state and counter
updates, the RFC block vector, and deterministic randomized cases.
Outputs were compared with the required OpenSSL reference.

This is functional correctness evidence, not an extension of the formal
memory-safety proof or a new physical-board timing measurement.
The log and detailed report are under `docs/evidence/extended/`.

## Extended safety validation — 2026-12-05

Both entry points passed safety analysis for public lengths 0–1025, each with exit status zero and an explicit No Safety Violation result.

The Jasmin implementation and original course configurations were unchanged. This extends the established length range under the documented checker assumptions and caller preconditions; it is not an unrestricted memory-safety or physical side-channel claim.

Logs and input hashes are under `docs/evidence/extended-safety/`.

## Repeated hardware benchmarks

Ten consecutive runs of the unchanged source were recorded after one build
and flash, at repository commit `d6f2cbe8294d251f7bed6d3cfc2e0a95c39f86ee`.
Every run completed successfully. Each operation has ten 100-call batches.
For 1024 bytes the mean is 24,860.598 cycles/call, median 24,860.52, sample
standard deviation 0.164506, and range 24,860.52–24,860.92. All recorded batch
averages meet the 25,000-cycle target. Individual-call worst-case timing and
stack usage were not measured.

The archived source, assembly, ELF and binary checksums matched their manifest;
the source matched the software-validated baseline. Harness hashes matched the
pinned files and documented benchmark transformations. Public logs, provenance,
statistics and plot reproduction are in [benchmarks/](../benchmarks/README.md).
The original archive is retained separately for binary artifact verification.
This evidence supersedes the earlier single-run performance limitation.

The missing libopencm3 generated-header issue was resolved before this session
by building the STM32F4 library. Project hardware targets now perform that
preparation before compiling the firmware; see [hardware-build.md](hardware-build.md).
This wrapper ordering was checked with host fixtures; the ten measurements
were made with the manually prepared library, before that wrapper was added.
