# Reproducing the checks

`toolchain.json` pins the course revision to
`c0510a9fed9bfac6976be1baad764edafcba427c`, identified by the comment in the
supplied GitHub ZIP. Its Nix files pin the Jasmin toolchain. The parent
repository's submodule entry determines the libopencm3 revision.

`make setup` clones that revision into `.course/ecsw-assignments-public`,
initializes its submodules, verifies the hashes of the three harness files it
manages, and overlays `src/chacha20.jazz`. It does not modify the source file
in this repository. Do not edit the managed harness files inside `.course`:
preparation reconstructs them from the pinned commit when switching modes.

## Preparation modes

| Mode | Firmware | Correctness runner | Benchmark runner |
| --- | --- | --- | --- |
| `original` | Original | Original | Original, through 256 bytes |
| `validation` | Original | Original test logic, corrected failure exit status | Original |
| `benchmark` | Only benchmark handler capacity raised to 1024 bytes | Corrected failure exit status | Adds 1024-byte case and corrects failure exit status |

The status changes make missing arguments, connection failures, and failed
assertions terminate with a nonzero exit code. They do not change expected
test outputs. The benchmark change does not enlarge the ordinary correctness
commands or their UART response buffers. Serial buffer handling is unchanged.

For an original-harness rerun, enter the course environment described in the
README, then run:

```bash
python3 tools/prepare_course.py --mode original
jasmin-ct --arch=arm-m4 src/chacha20.jazz
make -C .course/ecsw-assignments-public/assignment1-chacha20 test-qemu
make -C .course/ecsw-assignments-public/assignment1-chacha20 check-safety
make -C .course/ecsw-assignments-public/common/libopencm3 TARGETS=stm32/f4
make -C .course/ecsw-assignments-public/assignment1-chacha20 PLATFORM=stm32f4discovery SERIAL_PORT=/dev/ttyUSB0 test-board
```

The original correctness runner can print a failure without returning a
failure status. Inspect its actual PASS/FAIL output in this mode. The normal
project validation targets use the corrected status handling.

## Run times, checksum and board commands

The first `make setup` may download and build substantial dependencies. For
EXP47 the two safety ranges took about 36 and 40 minutes, running at the same
time, on a 4-core, 12 GB VM. `test-reference` checks the course Python model;
the QEMU targets execute the compiled ARM implementation. The extended suite
needs the OpenSSL command-line tool as its independent reference.

To verify that the published source matches its recorded checksum:

```bash
sha256sum -c docs/evidence/exp47/source.sha256
```

These commands **build and flash** the STM32F407G-DISC1. Connect the board and
the UART adapter, and adjust the serial port as needed:

```bash
make PLATFORM=stm32f4discovery SERIAL_PORT=/dev/ttyUSB0 test-board
make PLATFORM=stm32f4discovery SERIAL_PORT=/dev/ttyUSB0 bench-board
```

## Saving fresh evidence

These commands use Bash's pipeline failure handling so `tee` does not conceal
a failing Make command. The board commands flash firmware.

```bash
mkdir -p .logs
set -o pipefail
make check-ct 2>&1 | tee .logs/constant-time.txt
make test-qemu 2>&1 | tee .logs/qemu.txt
make check-safety 2>&1 | tee .logs/safety.txt
make PLATFORM=stm32f4discovery SERIAL_PORT=/dev/ttyUSB0 test-board 2>&1 | tee .logs/board.txt
make PLATFORM=stm32f4discovery SERIAL_PORT=/dev/ttyUSB0 bench-board 2>&1 | tee .logs/benchmark.txt
sha256sum src/chacha20.jazz > .logs/source.sha256
```

Review logs for usernames, device identifiers, and local paths before adding
selected evidence to the public repository. Dependencies, generated firmware,
and the local log directory are ignored by Git.

## Board dependency preparation

Project `test-board` and `bench-board` targets build libopencm3 before the
firmware so generated device headers exist before C compilation. Software-only
CI targets do not acquire this board dependency. `make prepare-board
PLATFORM=stm32f4discovery` prepares the validation checkout and library without
flashing or using a connected board. For benchmark mode, run `make
prepare-benchmark` followed by `make board-library PLATFORM=stm32f4discovery`.
See [hardware-build.md](hardware-build.md) for the fresh-checkout failure and fix.

The original-harness example above bypasses these wrappers, so it explicitly
builds the library first. See [the benchmark notes](../benchmarks/README.md) for
one-flash, ten-run measurements and for regenerating the recorded statistics
without hardware.
