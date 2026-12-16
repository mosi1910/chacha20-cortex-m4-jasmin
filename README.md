# ChaCha20 IETF for ARM Cortex-M4

[![Build and Verify](https://github.com/mosi1910/chacha20-cortex-m4-jasmin/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/mosi1910/chacha20-cortex-m4-jasmin/actions/workflows/ci.yml)

An optimized ChaCha20 IETF keystream in **Jasmin 2025.06.3** for the ARM
Cortex-M4, measured on real hardware (STM32F407G-DISC1) and checked with
constant-time analysis, memory-safety analysis and 708 OpenSSL-compared tests.

The first correct version needed **61,818.55 cycles** for 1,024 bytes. v1.3.1
needs **13,200.53**: 78.65% fewer cycles, or **4.68× faster**, and passes every
security check listed below.

The course target was **below 25,000 cycles**, which v1.0.0 met at 24,860.60.
Everything after that, v1.1.0 to v1.3.1, was optional work beyond the
assignment: a further 46.90% reduction.

![Cycles for 1,024 bytes by version](benchmarks/performance-v1.3.1.svg)

## At a glance

- **Result:** 1,024 bytes of keystream went from 61,818.55 cycles (60.37
  cycles/byte) in the [first correct version](docs/evidence/first-correct/) to
  **13,200.53 cycles (12.89 cycles/byte)** in v1.3.1: 46.90% fewer than the
  v1.0.0 release and 5.59% fewer than v1.2.0.
- **Fast at any address and length:** since v1.3.1, output to an unaligned
  address costs 13,987 cycles for 1,024 bytes instead of 38,325.
- **Verified:** constant-time checks, memory-safety analysis for 0–1,025-byte
  inputs, the course tests in QEMU, 708 extended cases against OpenSSL and 72
  board boundary cases. CI repeats the full chain on every source change.
- **Reproducible:** pinned Nix toolchain, a published [Docker verification
  image](#verify-with-the-published-container), checksummed sources and raw
  benchmark logs.
- **Skills shown:** low-level ARM optimization in a verified-crypto language,
  side-channel-aware engineering, formal safety tooling, hardware
  benchmarking, CI/CD with GitHub Actions, Nix and Docker.

An earlier experimental variant, EXP38_H_P0 at 13,660.53 cycles, never
completed its memory-safety analysis. Since v1.3.0 the released source is faster and does complete it;
the experiment is kept in [experimental/exp38](experimental/exp38/README.md)
for reference. The project started from a course assignment template; see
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
| v1.2.0 (EXP34_P) | historical | 13,981.52 | 13.65 | 29.74% | Passed, 1–256 and 0–1,025 B |
| v1.3.0 (EXP46) | historical | 13,204.53 | 12.90 | 33.65% | Passed, 1–256 and 0–1,025 B |
| **v1.3.1 (EXP47)** | [src/chacha20.jazz](src/chacha20.jazz) | **13,200.53** | **12.89** | **33.67%** | **Passed, 1–256 and 0–1,025 B** |
| EXP38_H_P0 | [experimental](experimental/exp38/chacha20.jazz) | 13,660.53 | 13.34 | 31.36% | Not completed |

The EXP46 and EXP47 values were each the same in separately flashed 100-call
batches; EXP34_P was measured again and gave its published value.
EXP38_H_P0 is a single 100-call batch average; EXP23 and the baseline are means
of ten batches. See the [EXP47 evidence](docs/evidence/exp47/) and the
[optimization history](docs/optimization-history.md#v131-any-address-and-any-length).

### Other lengths and addresses

The course benchmark, aligned output:

| Length | v1.2.0 | v1.3.0 | v1.3.1 | v1.3.1 vs v1.2.0 |
| ---: | ---: | ---: | ---: | ---: |
| 64 B | 1,582.52 | 1,536.53 | 1,522.53 | −3.79% |
| 128 B | 1,978.52 | 1,850.53 | 1,846.53 | −6.67% |
| 256 B | 3,714.52 | 3,472.53 | 3,468.53 | −6.62% |
| 1,024 B | 13,981.52 | 13,204.53 | 13,200.53 | −5.59% |

A [separate cycle-counter harness](docs/evidence/exp47/lengths-and-offsets.txt)
measured 15 lengths at two output addresses. Its values are about 11 cycles
below the course benchmark:

| Length | Output address | v1.2.0 | v1.3.0 | v1.3.1 |
| ---: | --- | ---: | ---: | ---: |
| 1 B | aligned | 2,093 | 1,989 | **1,520** |
| 192 B | aligned | 2,833 | 3,260 | **2,711** |
| 320 B | aligned | 4,569 | 4,882 | **4,333** |
| 1,023 B | aligned | 15,756 | 15,372 | **14,019** |
| 1,024 B | aligned | 13,970 | 13,193 | **13,187** |
| 1,025 B | aligned | 16,066 | 15,077 | **14,604** |
| 64 B | unaligned | 2,653 | 2,490 | **1,574** |
| 256 B | unaligned | 10,189 | 9,657 | **3,655** |
| 1,024 B | unaligned | 40,333 | 38,325 | **13,987** |

v1.3.0 was slower than v1.2.0 for an odd number of full blocks (192 and 320
bytes) and used a byte-by-byte path for unaligned output. v1.3.1 fixes both and
is the fastest of the three at every measured length and address.

v1.1.0 (EXP23) results at 64, 128 and 256 bytes, the A/B/A comparison and the
raw logs are in [benchmarks/exp23](benchmarks/exp23/README.md#exp23-at-other-lengths).

## Implementation

The cipher retains the IETF 256-bit key, 96-bit nonce, 32-bit block counter and
all 20 rounds. The optimized full-block paths use:

- A cached block core for aligned streams of at least 128 bytes: rows a, b and d
  of the state stay in registers, row c uses two registers, and the return
  address is saved on the stack to free the link register.
- Two blocks per loop pass, with the ten words the loop needs first kept in
  registers on entry.
- Loads and stores ordered by their measured cost on this board: grouped loads,
  and a store directly after loads.
- Deferred rotations folded into ARM ADD/EOR operands and unrolled double rounds.
- A 13-word counter-independent cache computed once per stream.
- Fused feed-forward and word output, with fixed offsets and counter reuse.
- Word stores that accept any output address, using the unaligned access support
  of the Cortex-M4. Only a final partial block goes through a buffer.

Only the public length selects the execution path. Key-dependent values are
processed using addition, XOR and fixed rotations.

[Optimization history](docs/optimization-history.md) ·
[Source](src/chacha20.jazz)

## Verification

| Check | Recorded EXP47 result | Evidence |
| --- | --- | --- |
| Cortex-M4 compilation and plain constant time | Passed | [Compile](docs/evidence/exp47/compile.txt), [CT](docs/evidence/exp47/check-ct.txt) |
| Course correctness tests | Passed in QEMU and on the board | [Reference](docs/evidence/exp47/test-reference.txt), [QEMU](docs/evidence/exp47/test-qemu.txt), [board](docs/evidence/exp47/test-board.txt) |
| Extended differential tests | 708 cases passed | [OpenSSL comparison under QEMU](docs/evidence/exp47/test-extended-qemu.txt) |
| Hardware boundary tests | 72 of 72 passed in four of six runs, including all three on an idle host, [see note](#verification) | [Lengths 1,023–1,025, offsets 0–3, both entry points, three keys](docs/evidence/exp47/board-boundaries.txt) |
| Memory safety | Both entry points passed | [Original 1–256 B](docs/evidence/exp47/check-safety.txt), [extended 0–1,025 B](docs/evidence/exp47/check-safety-extended.txt) |

All logs above are complete and belong to the exact EXP47 source. The 72-case
board test passed completely in four of six runs. The two runs with failures (five
cases each) shared the host computer with the safety analyses; all three runs on
an idle host passed. The serial adapter drops characters of an answer now and
then, as [control runs](docs/verification.md#failed-cases-in-the-board-boundary-runs)
with v1.2.0 also show.
[EXP46](docs/evidence/exp46/) (v1.3.0), [EXP34_P](docs/evidence/exp34p/)
(v1.2.0) and [EXP23](docs/evidence/exp23/) (v1.1.0) evidence is retained
unchanged.

Safety results apply under the checker assumptions and caller preconditions.
Functional tests provide evidence of correctness, not an exhaustive proof.
Plain constant-time checking does not establish resistance to power,
electromagnetic or fault attacks.

Full CI uses the pinned course Nix environment, retains verification artifacts
and runs without a board. Documentation-only pushes use a quick routing check.

[EXP47 evidence and source checksum](docs/evidence/exp47/) ·
[CI details](docs/ci.md) · [Test coverage](tests/README.md) ·
[Security model](docs/security.md)

## Verify with the published container

The [v1.2.0 verification image](https://github.com/mosi1910/chacha20-cortex-m4-jasmin/pkgs/container/chacha20-cortex-m4-jasmin-verify) runs on Linux AMD64 with Docker. It contains the v1.2.0 (`EXP34_P`) source and the pinned verification environment; there is no v1.3.x image, so use the [build steps](#build-and-reproduce) for the current source. The v1.1.0 image (EXP23) remains available under the `v1.1.0` tag.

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
build substantial dependencies; for `EXP47` the two safety
ranges took about 36 and 40 minutes, running at the same time, on a 4-core,
12 GB VM.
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

To verify that the published source matches the EXP47 checksum:

```bash
sha256sum -c docs/evidence/exp47/source.sha256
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
not arbitrary addresses or every possible 32-bit length. Since v1.3.1 the code
uses unaligned word accesses: it needs a core that supports them, such as the
Cortex-M4 with its default `UNALIGN_TRP = 0` setting, and output in normal memory. Full preconditions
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
