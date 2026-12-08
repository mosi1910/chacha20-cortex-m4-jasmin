# ChaCha20 IETF for ARM Cortex-M4

## Sub-20,000-cycle result

This version generates **1,024 bytes in 19,900.53 cycles (19.43 cycles/byte)**
on an STM32F407 with a 4-byte-aligned output buffer. Exactly this size and
alignment select the dedicated 16-block path. Earlier benchmark figures below
describe the previous published version.

See the [optimization history](docs/optimization-history.md) and
[benchmark and verification logs](docs/evidence/exp23/).

[![Build and Verify](https://github.com/mosi1910/chacha20-cortex-m4-jasmin/actions/workflows/ci.yml/badge.svg)](https://github.com/mosi1910/chacha20-cortex-m4-jasmin/actions/workflows/ci.yml)

An optimized ChaCha20 IETF keystream implementation in **Jasmin 2025.06.3**,
targeting ARM Cortex-M4. Developed from the Engineering Cryptographic Software
course template, with reproducible builds, differential tests, checker results
and measurements from an STM32F407G-DISC1.

**1024 bytes: 24,860.598 cycles per call, or 24.278 cycles per byte.** This is
the mean of ten 100-call hardware batches. Every recorded batch average meets
the 25,000-cycle course target.

## Implementation

The cipher uses a 256-bit key, 96-bit nonce, 32-bit block counter and 20 rounds.
Its aligned full-block core reduces register and memory overhead through:

- Eight state words cached in registers, with the remaining words on the stack.
- Rotations folded into ARM ADD/EOR operands and ten double rounds unrolled.
- Feed-forward fused with output, using aligned word stores directly into the
  caller's buffer.
- A buffered byte-store path for unaligned destinations and final partial blocks.

Length and alignment select public execution paths. Key-dependent words are
processed with addition, XOR and fixed rotations. See the
[implementation notes](docs/implementation.md) for instruction selection,
register lifetimes and the optimization sequence.

## Verification

| Check | Recorded result | Scope and evidence |
| --- | --- | --- |
| Compilation and plain constant time | Passed | Jasmin `arm-m4`; existing information-flow annotations |
| Course correctness tests | Passed in QEMU and on hardware | RFC vectors and randomized component/stream tests; [record](docs/verification.md) |
| Extended differential tests | **708 cases passed** under QEMU | OpenSSL comparison, lengths through 1025 B, offsets 0–3, guards and counter updates; [report](docs/evidence/extended/report.json) |
| Memory-safety checks | Both entry points passed | Original lengths 1–256 and extended lengths **0–1025**, under checker assumptions and caller preconditions; [report](docs/evidence/extended-safety/report.json) |
| Hosted CI | Passed | Compilation, plain CT, reference tests, both QEMU suites and both safety ranges; [recorded run](https://github.com/mosi1910/chacha20-cortex-m4-jasmin/actions/runs/47579907154) |

Full CI uses the pinned course Nix environment and external actions pinned to
commit IDs. It retains verification artifacts and runs without a board.
Documentation-only pushes use a quick routing check; code, build and checker
changes still select full verification. See
[CI details](docs/ci.md), [test coverage](tests/README.md) and the
[security model](docs/security.md). Tests provide functional evidence; the
project does not claim an exhaustive proof of RFC correctness or resistance
to power, electromagnetic or fault attacks.

## Performance

STM32F407G-DISC1, aligned output. The pinned HAL selects a 24 MHz benchmark
clock with zero flash wait states and measures elapsed cycles using SysTick.
Each row summarizes ten consecutive batches of 100 calls after one build and
flash. Harness timing overhead is included.

| Keystream length | Mean cycles/call | Mean cycles/byte |
| --- | ---: | ---: |
| 64 B | 1,880.560 | 29.384 |
| 128 B | 3,412.520 | 26.660 |
| 256 B | 6,476.520 | 25.299 |
| 1024 B | **24,860.598** | **24.278** |

![Mean cycles per call and byte on STM32F407](benchmarks/performance.png)

For 1024 bytes, batch averages range from **24,860.52 to 24,860.92 cycles**.
These are batch averages, not individual-call worst-case bounds. The standalone
block uses a different path and averages 1,912.54 cycles. Unaligned and partial
outputs are correctness-tested but have no timing bound from this session.
Stack usage was not measured.

[Raw logs and methodology](benchmarks/README.md) ·
[Batch measurements](benchmarks/analysis/batches.csv) ·
[Summary statistics](benchmarks/analysis/summary.csv)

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

To regenerate and test the recorded benchmark analysis without hardware:

```bash
make benchmark-analysis && make test-benchmark-analysis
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
