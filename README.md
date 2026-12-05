# ChaCha20 IETF in Jasmin for ARM Cortex-M4

[![Build and Verify](https://github.com/mosi1910/chacha20-cortex-m4-jasmin/actions/workflows/ci.yml/badge.svg)](https://github.com/mosi1910/chacha20-cortex-m4-jasmin/actions/workflows/ci.yml)

A constant-time ChaCha20 IETF keystream implementation in Jasmin, developed
and benchmarked on an STM32F407G-DISC1. The project explores how register
allocation, ARM shifted operands, and memory traffic affect cryptographic
software on a small embedded processor.

Ten 100-call hardware batches averaged **24,860.598 cycles per call** for
1024 bytes; every recorded batch average meets the 25,000-cycle target.

## Implementation

- 256-bit key, 96-bit nonce, and 32-bit block counter.
- Twenty ChaCha rounds with little-endian input and output.
- Eight state words cached in registers in the aligned full-block core.
- Rotations folded into ADD/EOR operands and ten double rounds unrolled.
- Direct word output for aligned complete blocks; a byte-safe buffered path
  handles unaligned destinations and final partial blocks.
- Plain constant-time checking with the existing Jasmin information-flow
  annotations. Control flow and memory addresses depend on public values.

The exported `crypto_stream_chacha20_ietf` function generates keystream, starting
at block counter zero. The course function named `chacha20_encrypt_bytes` also
generates keystream: its `msg_ptr` argument is intentionally unused. This
repository does not implement ChaCha20-Poly1305 or an authenticated-encryption
API.

## Recorded verification

| Check | Recorded result | Scope |
| --- | --- | --- |
| Jasmin compilation | Passed | Jasmin 2025.06.3, `arm-m4` |
| Plain `jasmin-ct` | Passed | Existing exported information-flow annotations |
| Course QEMU suite | All tests passed | RFC vectors and randomized component/keystream tests |
| Physical-board suite | All tests passed | Also rerun with the original course harness |
| Jasmin safety checker | No safety violations | Both supplied configurations, lengths **1–256 bytes** |
| 1024-byte benchmark | **24,860.598 cycles/call** | Mean of ten 100-call batches, aligned output |

These are development results recorded from the author's machine, not CI runs.
The safety-checker result does not establish a proof for other lengths. The
1024-byte benchmark measures time; it does not compare the output at that
length. See [verification details](docs/verification.md).

## Build and test

The implementation lives in [src/chacha20.jazz](src/chacha20.jazz). The original
course firmware, reference models, board support, and tests are fetched as a
separate dependency. Their revision is pinned in [toolchain.json](toolchain.json)
to the commit identified by the supplied source archive.

From this repository root, with Git, Make, and Python 3 available:

```bash
make setup
nix --extra-experimental-features 'nix-command flakes' develop ./.course/ecsw-assignments-public
```

The second command enters the pinned course environment. In that shell:

```bash
make compile
make check-ct
make test-reference
make test-qemu
make check-safety
```

`make test-reference` checks the upstream Python model. `make test-qemu` checks
the compiled Jasmin implementation. `make check-safety` uses the original
1–256-byte configurations without widening or weakening them.

The preparation script copies this project's implementation into the ignored
dependency checkout. It preserves the course correctness tests and makes their
runner return a failure status when a test fails. See
[reproduction notes](docs/reproduction.md) for all harness changes and for a
mode that uses the original runner unchanged.

### Physical-board validation and timing

The following commands build and **flash** an STM32F407G-DISC1. They need a
connected board and UART adapter; change the serial port as appropriate.

```bash
make PLATFORM=stm32f4discovery SERIAL_PORT=/dev/ttyUSB0 test-board
make PLATFORM=stm32f4discovery SERIAL_PORT=/dev/ttyUSB0 bench-board
```

The benchmark preparation raises only the benchmark handler's capacity to 1024
bytes and adds the corresponding host benchmark. It retains the correctness
handlers' existing limits. The hardware targets now prepare the board library before firmware
compilation; see [hardware build notes](docs/hardware-build.md). The repeated
measurement session used the same library preparation performed manually.

## Performance

Ten consecutive hardware runs, each measuring 100 calls per operation, used a
single flashed firmware image on STM32F407G-DISC1. The pinned HAL selects a
24 MHz benchmark clock and measures cycles with SysTick; output is aligned.

| Operation | Mean cycles/call | Median | Sample SD | Min | Max |
| --- | ---: | ---: | ---: | ---: | ---: |
| Standalone block, 64 B | 1912.540 | 1912.54 | 0.000000 | 1912.54 | 1912.54 |
| Keystream, 64 B | 1880.560 | 1880.52 | 0.126491 | 1880.52 | 1880.92 |
| Keystream, 128 B | 3412.520 | 3412.52 | 0.000000 | 3412.52 | 3412.52 |
| Keystream, 256 B | 6476.520 | 6476.52 | 0.000000 | 6476.52 | 6476.52 |
| Keystream, 1024 B | **24860.598** | 24860.52 | 0.164506 | 24860.52 | 24860.92 |

Every recorded 1024-byte batch average is below 25,000 cycles. These are batch
averages, not individual-call worst-case bounds. The mean is 24.277928 cycles
per byte. Standalone block and streaming API costs differ because they use
different implementation paths. Timing overhead has not been subtracted.

![Recorded hardware performance](benchmarks/performance.png)

[Raw evidence, methodology and reproduction](benchmarks/README.md).
[Batch data](benchmarks/analysis/batches.csv) and
[summary statistics](benchmarks/analysis/summary.csv) are regenerated with
`make benchmark-analysis`, without a board. Whole-firmware text/data/BSS sizes
are recorded; stack usage was not measured. The earlier single-run measurement
is retained separately in [benchmarks/results.csv](benchmarks/results.csv).
Design: [docs/implementation.md](docs/implementation.md).

## Attribution

Developed by **Mostafa Khoshsiyar** for Engineering Cryptographic Software,
using the template and infrastructure from
[cryptojedi/ecsw-assignments-public](https://github.com/cryptojedi/ecsw-assignments-public).
The supplied course materials identify RFC 8439 as the algorithm specification.

Development involved minor ChatGPT and Claude assistance. [AI_USAGE.md](AI_USAGE.md) describes their roles. See
[NOTICE.md](NOTICE.md) for provenance and the current licensing status.

## Extended correctness suite

The separate [extended test harness](tests/README.md) compares compiled ARM
outputs with OpenSSL for boundary lengths through 1025 bytes, destination
alignments 0–3, guard bytes, input integrity, and component counter updates.
Run `make test-extended-qemu` in the pinned environment. The default suite has
708 cases. All 708 cases passed against the compiled ARM implementation under QEMU.
See `docs/verification.md` and `docs/evidence/extended/`.

## Security model and wider safety checks

See [docs/security.md](docs/security.md) for secret/public data, caller
preconditions, nonce/counter limits, and the scope of the verification claims.
`make check-safety-extended` attempts both entry points over lengths 0–1025
using separate configurations. It records source/configuration hashes and
results under `.logs/security/extended-safety/`. A larger interval is an
additional proof obligation, not a result established by editing a config.
See [verification/README.md](verification/README.md) for the procedure.

## Automated software verification

The [Build and Verify workflow](.github/workflows/ci.yml) runs compilation,
plain constant-time checking, the original and extended QEMU suites, reference
model tests, and both safety ranges. It uses pinned action commit IDs and the
pinned course Nix environment, with logs and reports collected as artifacts.
See [docs/ci.md](docs/ci.md) for permissions, reproduction, and failure handling.

Check the [Actions page](https://github.com/mosi1910/chacha20-cortex-m4-jasmin/actions/workflows/ci.yml)
for the actual result. Adding a workflow does not establish that it has passed.
Hardware tests and timing remain separate; this workflow never flashes a board.
