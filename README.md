# ChaCha20 IETF for ARM Cortex-M4

[![Build and Verify](https://github.com/mosi1910/chacha20-cortex-m4-jasmin/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/mosi1910/chacha20-cortex-m4-jasmin/actions/workflows/ci.yml)

A fast ChaCha20 keystream generator for small ARM microcontrollers, written in
[Jasmin](https://github.com/jasmin-lang/jasmin), a language for cryptographic
code that can be checked by tools. It is measured on a real STM32F407 board.

- **Fast:** 1,024 bytes take **13,200.53 cycles** (12.89 cycles/byte). The first
  correct version needed 61,818.55, so it is **4.68× faster**.
- **Checked:** constant-time analysis, memory-safety analysis, and 708 test
  cases compared with OpenSSL all pass.
- **Reproducible:** pinned tools, a Docker image, checksums and raw logs.

![Cycles for 1,024 bytes by version](benchmarks/performance-v1.3.1.svg)

## Results

| Version | Cycles for 1,024 B | Fewer than previous | Main change |
| --- | ---: | ---: | --- |
| [First correct version](docs/evidence/first-correct/) | 61,818.55 | | |
| [v1.0.0](docs/releases/v1.0.0.md) | 24,860.60 | 59.78% | Met the course target of 25,000 cycles |
| [v1.1.0](docs/releases/v1.1.0.md) | 19,900.61 | 19.95% | Rotations folded into other instructions; repeated work done once |
| [v1.2.0](docs/releases/v1.2.0.md) | 13,981.52 | 29.74% | New block core that keeps most of the state in registers |
| [v1.3.0](docs/releases/v1.3.0.md) | 13,204.53 | 5.56% | Cheaper order of loads and stores; two blocks per loop pass |
| **[v1.3.1](docs/releases/v1.3.1.md)** | **13,200.53** | 0.03% | Fast at any output address and length |

v1.3.1 looks like a small step in this table because the gain is elsewhere:
1,024 bytes written to an unaligned address went from 38,325 to 13,987 cycles.

Measured on STM32F407G-DISC1 at 24 MHz with zero flash wait states, using the
course benchmark and aligned output.
[Other lengths and methodology](benchmarks/README.md) ·
[How each step was found](docs/optimization-history.md)

## Verification

| Check | Result for v1.3.1 |
| --- | --- |
| [Constant time](docs/evidence/exp47/check-ct.txt) | Passed |
| Memory safety, [1–256](docs/evidence/exp47/check-safety.txt) and [0–1,025 bytes](docs/evidence/exp47/check-safety-extended.txt) | Passed for both entry points |
| Course tests, in [QEMU](docs/evidence/exp47/test-qemu.txt) and on the [board](docs/evidence/exp47/test-board.txt) | Passed |
| [Comparison with OpenSSL](docs/evidence/exp47/test-extended-qemu.txt) in QEMU | All 708 cases passed |
| [Boundary lengths and addresses on the board](docs/evidence/exp47/board-boundaries.txt) | All 72 cases passed in four of six runs; two runs had [serial link errors](docs/verification.md#failed-cases-in-the-board-boundary-runs) |

CI repeats the software checks on every source change. They are strong evidence
but not a complete proof, and they do not cover power, electromagnetic or fault
attacks. [Full verification record](docs/verification.md) ·
[Security model](docs/security.md)

## Try it with Docker

The [verification image](https://github.com/mosi1910/chacha20-cortex-m4-jasmin/pkgs/container/chacha20-cortex-m4-jasmin-verify)
contains v1.3.1 and all tools. It needs no board and runs on Linux AMD64:

```bash
docker run --rm --platform linux/amd64 --network none \
  ghcr.io/mosi1910/chacha20-cortex-m4-jasmin-verify:v1.3.1 verify
```

Use `verify-full` instead of `verify` to add the memory-safety analysis, which
takes much longer. The image was published only after `verify-full` passed in
its [build run](https://github.com/mosi1910/chacha20-cortex-m4-jasmin/actions/runs/49770238145).

## Build and reproduce

On Linux with Git, Make, Python 3, Nix and OpenSSL:

```bash
git clone https://github.com/mosi1910/chacha20-cortex-m4-jasmin.git
cd chacha20-cortex-m4-jasmin
make setup
nix --extra-experimental-features 'nix-command flakes' develop ./.course/ecsw-assignments-public
```

Then, in the shell that opens:

```bash
make compile check-ct test-reference test-qemu test-extended-qemu
make check-safety check-safety-extended
```

No board is needed. See the [reproduction notes](docs/reproduction.md) for
run times, board tests and benchmarks.

## Using the code

The source is one file, [src/chacha20.jazz](src/chacha20.jazz).
`crypto_stream_chacha20_ietf` writes keystream starting at counter zero. It
does not authenticate data and is not ChaCha20-Poly1305. Never use a nonce twice
with the same key. Read the [caller requirements](docs/security.md#caller-preconditions)
first, including the one about unaligned output.

## More

[Implementation](docs/implementation.md) ·
[All documentation](docs/README.md) ·
[CI](docs/ci.md) ·
[An experiment that was not released](experimental/exp38/README.md)

**Skills shown:** low-level ARM optimization in a verified-crypto language,
side-channel-aware engineering, formal safety tooling, hardware benchmarking,
CI/CD with GitHub Actions, Nix and Docker.

## Attribution

Developed by **Mostafa Khoshsiyar** for Engineering Cryptographic Software,
using the template, interfaces and infrastructure from
[cryptojedi/ecsw-assignments-public](https://github.com/cryptojedi/ecsw-assignments-public).
The course harness is fetched as a pinned dependency. See [NOTICE.md](NOTICE.md)
for provenance and licensing status.

ChatGPT assisted with implementation drafts, optimization, test tooling and
documentation. Claude assisted with environment setup, interpreting tool output,
performance analysis and review, including the suggestion to inline quarterround.
