# ChaCha20 IETF in Jasmin for ARM Cortex-M4

[![Build and Verify](https://github.com/mosi1910/chacha20-cortex-m4-jasmin/actions/workflows/ci.yml/badge.svg)](https://github.com/mosi1910/chacha20-cortex-m4-jasmin/actions/workflows/ci.yml)

A constant-time ChaCha20 IETF keystream implementation in Jasmin, developed
and benchmarked on an STM32F407G-DISC1. The project explores how register
allocation, ARM shifted operands, and memory traffic affect cryptographic
software on a small embedded processor.

The recorded 1024-byte benchmark averaged **24,860.52 cycles per call** over
100 calls, meeting the course target of 25,000 cycles.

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
| 1024-byte benchmark | **24,860.52 cycles/call** | Average of 100 calls, aligned output |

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
handlers' existing limits. These new project wrappers have been checked with
local dependency fixtures; the complete wrapper-driven native build has not
yet been rerun on the board.

## Performance

Board: STM32F407G-DISC1, Cortex-M4. The supplied STM32F4 HAL selects a 24 MHz
benchmark clock with zero flash wait states and measures elapsed cycles using
SysTick. Each entry below reports the course harness's total divided by 100.

| Operation | Total cycles, 100 calls | Cycles/call |
| --- | ---: | ---: |
| Standalone block | 191,254 | 1,912.54 |
| Keystream, 64 bytes | 188,052 | 1,880.52 |
| Keystream, 128 bytes | 341,252 | 3,412.52 |
| Keystream, 256 bytes | 647,652 | 6,476.52 |
| Keystream, 1024 bytes | 2,486,052 | **24,860.52** |

The standalone block and aligned streaming core use different paths, so their
per-block costs differ. The measurements include harness timing overhead and
are averages, not individual-call worst-case bounds. The final implementation
has one recorded 100-call benchmark run; repeated runs of an earlier revision
are not counted as repetitions of this result.

Machine-readable results: [benchmarks/results.csv](benchmarks/results.csv).
Design and optimization sequence: [docs/implementation.md](docs/implementation.md).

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
