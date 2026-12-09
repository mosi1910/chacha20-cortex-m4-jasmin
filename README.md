# ChaCha20 IETF for ARM Cortex-M4

[![Build and Verify](https://github.com/mosi1910/chacha20-cortex-m4-jasmin/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/mosi1910/chacha20-cortex-m4-jasmin/actions/workflows/ci.yml)

An optimized ChaCha20 IETF keystream implementation in **Jasmin 2025.06.3**
for ARM Cortex-M4, developed for Engineering Cryptographic Software and tested
on an STM32F407G-DISC1.

**1,024 bytes in 19,900.606 cycles (19.43 cycles/byte)** with 4-byte-aligned
output. This is a 19.95% reduction in cycles from the previous published
baseline and meets the course target of 25,000 cycles.

## Performance

Measured on STM32F407G-DISC1 with aligned output, using the course SysTick
benchmark harness. The pinned HAL selects a 24 MHz clock with zero flash wait
states. Harness timing overhead is included.

| Keystream length | Published baseline (cycles) | EXP23 (cycles) | EXP23 cycles/byte | Cycle reduction |
| --- | ---: | ---: | ---: | ---: |
| 64 B | 1,880.56 | 1,567.53 | 24.49 | 16.65% |
| 128 B | 3,412.52 | 2,701.53 | 21.11 | 20.83% |
| 256 B | 6,476.52 | 5,179.53 | 20.23 | 20.03% |
| **1,024 B** | 24,860.60 | **19,900.61** | 19.43 | 19.95% |

Both versions are summarized over ten 100-call batches per operation.
All ten EXP23 1,024-byte batch averages are below 20,000 cycles
(range 19,900.53–19,900.91; sample SD 0.160222 cycles). A same-session A/B/A comparison for the
last optimization recorded **20,059.53 → 19,900.53 → 20,059.53 cycles** per
1,024-byte call. These are batch averages, not individual-call worst-case bounds.

The sub-20,000 result applies to exactly 1,024 bytes with 4-byte-aligned output.
Other lengths and unaligned destinations are supported; no equivalent timing
bound is claimed for them. The standalone block function increased from
1,912.54 to 1,964.54 cycles. Stack usage was not measured.

[Optimization history](docs/optimization-history.md) ·
[EXP23 hardware logs](docs/evidence/exp23/EXP23-board.txt) ·
[A/B/A results](docs/evidence/exp23/results-1024.txt) ·
[Repeated EXP23 results and raw logs](benchmarks/exp23/README.md) ·
[Historical benchmark analysis and methodology](benchmarks/README.md)

![Baseline vs EXP23 mean cycles](benchmarks/exp23/performance.svg)

## Implementation

The cipher retains the IETF 256-bit key, 96-bit nonce, 32-bit block counter and
all 20 rounds. The optimized full-block paths use:

- Eight register-resident state words and selective forwarding between
  quarter-rounds to reduce stack traffic.
- Deferred rotations folded into ARM ADD/EOR operands and unrolled double rounds.
- Precomputation of three counter-independent first-round column quarter-rounds
  for aligned streams of at least 128 bytes.
- Fused feed-forward and aligned word output, with fixed offsets and counter reuse.
- Sixteen consecutive cached block calls for exactly 1,024 aligned bytes,
  eliminating block-loop overhead.
- A buffered byte-store fallback for unaligned destinations and partial blocks.

Length and alignment select public execution paths. Key-dependent values are
processed using addition, XOR and fixed rotations.

[Optimization history](docs/optimization-history.md) ·
[Source](src/chacha20.jazz)

## Verification

| Check | Recorded EXP23 result | Evidence |
| --- | --- | --- |
| Cortex-M4 compilation and plain constant time | Passed | [Full CI run](https://github.com/mosi1910/chacha20-cortex-m4-jasmin/actions/runs/48141526351) |
| Course correctness tests | Passed in QEMU and on hardware | [QEMU](docs/evidence/exp23/qemu.txt), [board](docs/evidence/exp23/EXP23-board-correctness.txt) |
| Extended differential tests | 708 cases passed | [OpenSSL comparison under QEMU](docs/evidence/exp23/test-extended-qemu.txt) |
| Hardware boundary tests | 24 cases passed | [Lengths 1,023–1,025, offsets 0–3, both entry points](docs/evidence/exp23/EXP23-board-boundaries-38400.txt) |
| Memory safety | Both entry points passed | [Original 1–256 B](docs/evidence/exp23/check-safety-1-256.txt), [extended 0–1,025 B](docs/evidence/exp23/check-safety-extended.txt) |
| GitHub Actions | Passed | [Post-merge run](https://github.com/mosi1910/chacha20-cortex-m4-jasmin/actions/runs/48155138101) |

Safety results apply under the checker assumptions and caller preconditions.
Functional tests provide evidence of correctness, not an exhaustive proof.
Plain constant-time checking does not establish resistance to power,
electromagnetic or fault attacks.

Full CI uses the pinned course Nix environment, retains verification artifacts
and runs without a board. Documentation-only pushes use a quick routing check.

[EXP23 evidence and source checksum](docs/evidence/exp23/) ·
[CI details](docs/ci.md) · [Test coverage](tests/README.md) ·
[Security model](docs/security.md)

## Verify with the published container

The [v1.1.0 verification image](https://github.com/mosi1910/chacha20-cortex-m4-jasmin/pkgs/container/chacha20-cortex-m4-jasmin-verify) runs on Linux AMD64 with Docker. It contains the released source and the pinned verification environment.

```bash
docker pull --platform linux/amd64 ghcr.io/mosi1910/chacha20-cortex-m4-jasmin-verify:v1.1.0
docker run --rm --platform linux/amd64 --network none \
  ghcr.io/mosi1910/chacha20-cortex-m4-jasmin-verify:v1.1.0 verify-full
```

The [package workflow](https://github.com/mosi1910/chacha20-cortex-m4-jasmin/actions/runs/48276073017) passed compilation, constant-time checks, reference tests, QEMU tests, and safety analysis before publishing the image. QEMU verification runs in the container. The STM32F407 cycle counts above come from physical hardware measurements.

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
build substantial dependencies; safety analysis can take several minutes.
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

To verify that the published source matches the EXP23 checksum:

```bash
sha256sum -c docs/evidence/exp23/source.sha256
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
