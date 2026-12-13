# ChaCha20 IETF for ARM Cortex-M4

[![Build and Verify](https://github.com/mosi1910/chacha20-cortex-m4-jasmin/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/mosi1910/chacha20-cortex-m4-jasmin/actions/workflows/ci.yml)

An optimized ChaCha20 IETF keystream in **Jasmin 2025.06.3** for the ARM
Cortex-M4, measured on real hardware (STM32F407G-DISC1) and checked with
constant-time analysis, memory-safety analysis and 708 OpenSSL-compared tests.

The first correct version needed **61,818.55 cycles** for 1,024 bytes. v1.2.0
needs **13,981.52**: 77.38% fewer cycles, or **4.42× faster**, and passes every
security check listed below.

The course target was **below 25,000 cycles**, which v1.0.0 met at 24,860.60.
Everything after that, v1.1.0 and v1.2.0, was optional work beyond the
assignment: a further 43.76% reduction.

![Cycles for 1,024 bytes by version](benchmarks/performance-v1.2.0.svg)

## At a glance

- **Result:** 1,024 bytes of keystream went from 61,818.55 cycles (60.37
  cycles/byte) in the [first correct version](docs/evidence/first-correct/) to
  **13,981.52 cycles (13.65 cycles/byte)** in v1.2.0: 43.76% fewer than the
  v1.0.0 release and 29.74% fewer than v1.1.0.
- **Verified:** constant-time checks, memory-safety analysis for 0–1,025-byte
  inputs, the course tests in QEMU, 708 extended cases against OpenSSL and 72
  board boundary cases. CI repeats the full chain on every source change.
- **Reproducible:** pinned Nix toolchain, a published [Docker verification
  image](#verify-with-the-published-container), checksummed sources and raw
  benchmark logs.
- **Skills shown:** low-level ARM optimization in a verified-crypto language,
  side-channel-aware engineering, formal safety tooling, hardware
  benchmarking, CI/CD with GitHub Actions, Nix and Docker.

A faster experimental variant reaches **13,660.53 cycles**; it passes every
correctness and hardware check, but its memory-safety analysis did not
complete, so it is published separately in
[experimental/exp38](experimental/exp38/README.md) and is not the verified
source. The project started from a course assignment template; see
[Attribution](#attribution) and [NOTICE.md](NOTICE.md).

## Performance

Measured on STM32F407G-DISC1 with aligned output, using the course SysTick
benchmark harness. The pinned HAL selects a 24 MHz clock with zero flash wait
states. Harness timing overhead is included.

| Version | Source | 1,024 B (cycles) | Cycles/byte | Reduction vs EXP23 | Memory safety |
| --- | --- | ---: | ---: | ---: | --- |
| First correct version | [evidence](docs/evidence/first-correct/) | 61,818.55 | 60.37 | | |
| v1.0.0 (met the course target of < 25,000) | historical | 24,860.60 | 24.28 | | |
| v1.1.0 (EXP23) | historical | 19,900.61 | 19.43 | | Passed |
| **v1.2.0 (EXP34_P)** | [src/chacha20.jazz](src/chacha20.jazz) | **13,981.52** | **13.65** | **29.74%** | **Passed, 1–256 and 0–1,025 B** |
| EXP38_H_P0 | [experimental](experimental/exp38/chacha20.jazz) | 13,660.53 | 13.34 | 31.36% | Not completed |

The EXP34_P and EXP38_H_P0 values are single 100-call batch averages measured
in the same board session as their predecessors; EXP23 and the baseline are
means of ten batches. EXP34_P was measured only at 1,024 bytes. See the
[EXP34_P evidence](docs/evidence/exp34p/) and the
[optimization history](docs/optimization-history.md#after-exp23-the-v120-block-core).

v1.1.0 (EXP23) results at 64, 128 and 256 bytes, the A/B/A comparison and the
raw logs are in [benchmarks/exp23](benchmarks/exp23/README.md#exp23-at-other-lengths).

## Implementation

The cipher retains the IETF 256-bit key, 96-bit nonce, 32-bit block counter and
all 20 rounds. The optimized full-block paths use:

- A cached block core for aligned streams of at least 128 bytes: rows a, b and d
  of the state stay in registers, row c uses two registers, and the return
  address is saved on the stack to free the link register.
- Loads issued in groups, because isolated loads cost more on this board.
- Deferred rotations folded into ARM ADD/EOR operands and unrolled double rounds.
- A 13-word counter-independent cache computed once per stream.
- Fused feed-forward and aligned word output, with fixed offsets and counter reuse.
- Sixteen consecutive cached block calls for exactly 1,024 aligned bytes,
  eliminating block-loop overhead.
- A buffered byte-store fallback for unaligned destinations and partial blocks.

Length and alignment select public execution paths. Key-dependent values are
processed using addition, XOR and fixed rotations.

[Optimization history](docs/optimization-history.md) ·
[Source](src/chacha20.jazz)

## Verification

| Check | Recorded EXP34_P result | Evidence |
| --- | --- | --- |
| Cortex-M4 compilation and plain constant time | Passed | [Compile](docs/evidence/exp34p/compile.txt), [CT](docs/evidence/exp34p/check-ct.txt) |
| Course correctness tests | Passed in QEMU | [Reference](docs/evidence/exp34p/test-reference.txt), [QEMU](docs/evidence/exp34p/test-qemu.txt) |
| Extended differential tests | 708 cases passed | [OpenSSL comparison under QEMU](docs/evidence/exp34p/test-extended-qemu.txt) |
| Hardware boundary tests | 72 cases passed | [Lengths 1,023–1,025, offsets 0–3, both entry points, three keys](docs/evidence/exp34p/board-boundaries-excerpt.txt) |
| Memory safety | Both entry points passed | [Original 1–256 B](docs/evidence/exp34p/check-safety.txt), [extended 0–1,025 B](docs/evidence/exp34p/check-safety-extended.txt) |

The software logs above are from one complete rerun of the exact EXP34_P source;
the hardware boundary result is a transcription of the recorded terminal output.
[EXP23 evidence](docs/evidence/exp23/) for v1.1.0 is retained unchanged.

Safety results apply under the checker assumptions and caller preconditions.
Functional tests provide evidence of correctness, not an exhaustive proof.
Plain constant-time checking does not establish resistance to power,
electromagnetic or fault attacks.

Full CI uses the pinned course Nix environment, retains verification artifacts
and runs without a board. Documentation-only pushes use a quick routing check.

[EXP34_P evidence and source checksum](docs/evidence/exp34p/) ·
[CI details](docs/ci.md) · [Test coverage](tests/README.md) ·
[Security model](docs/security.md)

## Verify with the published container

The [v1.2.0 verification image](https://github.com/mosi1910/chacha20-cortex-m4-jasmin/pkgs/container/chacha20-cortex-m4-jasmin-verify) runs on Linux AMD64 with Docker. It contains the v1.2.0 (`EXP34_P`) source and the pinned verification environment. The v1.1.0 image (EXP23) remains available under the `v1.1.0` tag.

```bash
docker pull --platform linux/amd64 ghcr.io/mosi1910/chacha20-cortex-m4-jasmin-verify:v1.2.0
docker run --rm --platform linux/amd64 --network none \
  ghcr.io/mosi1910/chacha20-cortex-m4-jasmin-verify:v1.2.0 verify-full
```

The [package workflow](https://github.com/mosi1910/chacha20-cortex-m4-jasmin/actions/runs/49039175962) passed compilation, constant-time checks, reference tests, QEMU tests, and safety analysis before publishing the image. QEMU verification runs in the container. The STM32F407 cycle counts above come from physical hardware measurements.

## Build and reproduce

On a Linux host with Git, Make, Python 3, Nix and the OpenSSL command-line tool:

```bash
git clone https://github.com/mosi1910/chacha20-cortex-m4-jasmin.git
cd chacha20-cortex-m4-jasmin
make setup
nix --extra-experimental-features 'nix-command flakes' develop ./.course/ecsw-assignments-public
```

The last command enters the pinned course environment. From the project root
in that shell, run the software checks:

```bash
make compile &&
make check-ct &&
make test-reference &&
make test-qemu &&
make test-extended-qemu &&
make check-safety &&
make check-safety-extended
```

These checks require **no physical board**. The first setup may download and
build substantial dependencies; for `EXP34_P` the two safety
ranges took about 49 and 80 minutes on a 4-core, 12 GB VM.
OpenSSL is the required independent oracle for the extended suite.
`test-reference` checks the course Python model; the QEMU targets execute the
compiled ARM implementation.

The historical analyzer retrieves its measured source from the pinned v1.0.0
Git revision. Use a full clone containing that commit to regenerate its analysis:

```bash
make benchmark-analysis
make test-benchmark-analysis
```

The [EXP23 repeated benchmark](benchmarks/exp23/README.md) is archived separately.

To verify that the published source matches the EXP34_P checksum:

```bash
sha256sum -c docs/evidence/exp34p/source.sha256
```

The source is [src/chacha20.jazz](src/chacha20.jazz). Setup fetches the course
harness at the revision in [toolchain.json](toolchain.json), initializes its
submodules and installs this implementation into the generated checkout.
The [reproduction notes](docs/reproduction.md) document preparation modes and
runner exit-status fixes. The original course safety configurations stay intact.

### Optional hardware checks

These commands **build and flash** the STM32F407G-DISC1. Connect the board and
UART adapter to the machine running them, and adjust the serial port as needed:

```bash
make PLATFORM=stm32f4discovery SERIAL_PORT=/dev/ttyUSB0 test-board
make PLATFORM=stm32f4discovery SERIAL_PORT=/dev/ttyUSB0 bench-board
```

The targets build libopencm3 before firmware compilation. See
[hardware preparation](docs/hardware-build.md) and the
[one-flash, repeated benchmark procedure](benchmarks/README.md#repeat-measurements-on-hardware).

## API and security limits

`crypto_stream_chacha20_ietf` generates keystream starting at counter zero.
The course component named `chacha20_encrypt_bytes` also emits keystream;
its message pointer is unused. Each component call consumes a counter value
for a partial final block and discards the unused bytes. This API provides
no authentication or ChaCha20-Poly1305.

Callers must ensure nonce uniqueness per key, valid disjoint buffers, enough
output capacity and no counter exhaustion. Plain constant-time checking applies
to secret-dependent branches and addresses under the existing annotations and
checker model. The safety result covers the configured lengths and assumptions,
not arbitrary addresses or every possible 32-bit length. Full preconditions
and side-channel limits are in [docs/security.md](docs/security.md).

The [documentation index](docs/README.md) maps the repository layout and
evidence locations.

## Attribution

Developed by **Mostafa Khoshsiyar** for Engineering Cryptographic Software,
using the template, interfaces and infrastructure from
[cryptojedi/ecsw-assignments-public](https://github.com/cryptojedi/ecsw-assignments-public).
The course harness is fetched as a pinned dependency. See [NOTICE.md](NOTICE.md)
for provenance and licensing status.

ChatGPT assisted with implementation drafts, optimization, test tooling and
documentation. Claude assisted with environment setup, interpreting tool output,
performance analysis and review, including the suggestion to inline quarterround.
