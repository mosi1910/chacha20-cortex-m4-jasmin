# Hardware benchmark evidence

## Current EXP47 result

EXP47 (v1.3.1): 13,200.53 cycles per aligned 1,024-byte call, the same in two separately flashed 100-call batches. The same session measured 1,522.53, 1,846.53 and 3,468.53 cycles for 64, 128 and 256 bytes. See the [benchmark log](../docs/evidence/exp47/benchmark.txt) and [other lengths and an unaligned output](../docs/evidence/exp47/lengths-and-offsets.txt).

### Comparison with the previous releases

The course benchmark, aligned output:

| Length | v1.2.0 | v1.3.0 | v1.3.1 | v1.3.1 vs v1.2.0 |
| ---: | ---: | ---: | ---: | ---: |
| 64 B | 1,582.52 | 1,536.53 | 1,522.53 | −3.79% |
| 128 B | 1,978.52 | 1,850.53 | 1,846.53 | −6.67% |
| 256 B | 3,714.52 | 3,472.53 | 3,468.53 | −6.62% |
| 1,024 B | 13,981.52 | 13,204.53 | 13,200.53 | −5.59% |

A [separate cycle-counter harness](../docs/evidence/exp47/lengths-and-offsets.txt)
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

## Previous EXP46 result

EXP46 (v1.3.0): 13,204.53 cycles per aligned 1,024-byte call, the same in two separately flashed 100-call batches. The same session measured 1,536.53, 1,850.53 and 3,472.53 cycles for 64, 128 and 256 bytes. See the [benchmark log](../docs/evidence/exp46/benchmark.txt), the [v1.2.0 control](../docs/evidence/exp46/benchmark-exp34p.txt) and [other lengths and an unaligned output](../docs/evidence/exp46/lengths-and-offsets.txt).

## Previous EXP34_P result

EXP34_P (v1.2.0): 13,981.52 cycles per aligned 1,024-byte call, one 100-call batch. See the [benchmark excerpt](../docs/evidence/exp34p/benchmark-1024-excerpt.txt). Its other lengths were first measured as the control for EXP46.

## Previous EXP23 results

[EXP23 repeated benchmark](exp23/README.md): 19,900.606 cycles per 1,024-byte call, mean of ten 100-call batches; every batch average is below 20,000 cycles. See the [comparison chart](exp23/performance.svg) and [raw logs](exp23/raw/EXP23-benchmarks-cxDzr9/).

## Historical baseline

The recorded session is `raw/session-20261205-233724-3qyzPh/`: ten consecutive
runs on the STM32F407G-DISC1, with 100 calls per operation in each run.
One firmware image was built and flashed before all ten runs. The repository
worktree was clean at commit `d6f2cbe8294d251f7bed6d3cfc2e0a95c39f86ee`.

| Operation | Mean cycles/call | Median | Sample SD | Min | Max |
| --- | ---: | ---: | ---: | ---: | ---: |
| Standalone block, 64 B | 1912.540 | 1912.54 | 0.000000 | 1912.54 | 1912.54 |
| Keystream, 64 B | 1880.560 | 1880.52 | 0.126491 | 1880.52 | 1880.92 |
| Keystream, 128 B | 3412.520 | 3412.52 | 0.000000 | 3412.52 | 3412.52 |
| Keystream, 256 B | 6476.520 | 6476.52 | 0.000000 | 6476.52 | 6476.52 |
| Keystream, 1024 B | **24860.598** | 24860.52 | 0.164506 | 24860.52 | 24860.92 |

Every recorded 1024-byte batch average is below 25,000 cycles. The largest
average has 139.08 cycles of margin (0.55632%). The mean is 24.277928 cycles
per byte. These measurements include the harness timing overhead; it is not
subtracted. Each statistical sample is a 100-call average. Ten batches give
1000 calls per operation, but the logs contain no individual-call timings.
The range and SD are therefore not individual-call bounds. Identical batch
sums do not establish resistance to timing attacks; see the separate
constant-time checks and [security model](../docs/security.md).

![Mean cycles per call and byte](performance.png)

## Measurement conditions and scope

- Cortex-M4, `stm32f4discovery`, 4-byte aligned output buffers.
- The pinned STM32F4 HAL selects a 24 MHz benchmark clock, zero flash wait
  states, and SysTick with its AHB clock source. The frequency is established
  from the configuration, not an external frequency measurement.
- Jasmin 2025.06.3, `arm-m4`; ARM GCC 13.3.1 20240614 (Arm GNU Toolchain
  13.3.Rel1). The source is unchanged from the software-validated baseline.
- The stream benchmark repeats the fixed key and nonce from the course
  handler. This is a timing experiment; applications must avoid reuse.
- This session measures aligned complete blocks, not the unaligned byte path
  or final partial blocks. Correctness tests cover those paths separately.
- The standalone block and streaming API use different implementation paths.
  The block benchmark is not an estimate of the aligned streaming core cost.

The `arm-none-eabi-size` output describes the **entire benchmark firmware**:
text 18,440 B, initialized data 136 B, BSS 5,420 B. Text plus data is 18,576 B,
matching the archived binary length. These are not isolated cipher sizes.
Stack usage and maximum runtime RAM usage were **not measured**.

## Regenerate analysis without a board

From the repository root:

```bash
make benchmark-analysis
make test-benchmark-analysis
```

The analyzer uses only Python's standard library. It checks the public-file
manifest, measured-source identity, exact run count, success markers and all
five operation records per run. It derives statistics from integer cycle
sums rather than the rounded display lines. It writes:

- `analysis/batches.csv`: 50 batch records, including original integer sums.
- `analysis/summary.csv`: mean, median, sample SD (denominator n-1), min, max,
  and mean cycles per byte for each operation.
- `analysis/report.json`: statistics and session metadata.
- `analysis/summary.md`: readable generated results.

`results.csv` preserves the earlier single-run development measurement. It is
not added as an eleventh sample to this session.

Plot generation is optional and needs Matplotlib. The supplied images were
generated with Matplotlib 3.10.8. For example, in a separate Python environment
with `venv` and `pip` available:

```bash
python3 -m venv .build/plot-env
.build/plot-env/bin/python -m pip install 'matplotlib==3.10.8'
.build/plot-env/bin/python benchmarks/plot_results.py
```

The core analysis and software checks do not require this plotting package.
PNG and SVG exports are included; numerical values come from the CSV.

## Provenance and retained artifacts

`session.json` records the measured repository and course commits, compiler,
source/assembly/ELF/binary hashes, and hashes of the public evidence files.
The ten runner logs are preserved byte for byte. Only trailing blank lines in
the compiler-version metadata were removed for Git whitespace checks; the
original archived compiler-log hash is recorded in `session.json`.
The supplied archive's four source/firmware SHA-256 entries were verified.
The source matched the verified project source. The four harness hashes were
also checked against the pinned course files and documented benchmark changes.

The full archive additionally contains the generated assembly, ELF, binary,
source snapshot, build/flash log and preparation output. Retain that archive
locally; this public evidence directory does not redistribute those artifacts
or the course C source. The analysis tool checks the public evidence and pinned historical
source; it cannot recheck omitted binary artifacts without the original archive.
Checksums establish file identity, not an independent hardware measurement.

Archive: `session-20261205-233724-3qyzPh.tar.bz2`.
SHA-256: `3fe7af83a2473541ba0a1ac93f0955e44da1129ff2e140112bb23799624cbeb5`.

## Repeat measurements on hardware

Run in the pinned course environment with the board and UART adapter visible
to the machine running the commands. These commands **flash** the board once,
then invoke the host runner ten times without rebuilding or reflashing:

```bash
mkdir -p .logs/benchmarks
make prepare-benchmark
make board-library PLATFORM=stm32f4discovery
make -C .course/ecsw-assignments-public/assignment1-chacha20 PLATFORM=stm32f4discovery clean
make -C .course/ecsw-assignments-public/assignment1-chacha20 PLATFORM=stm32f4discovery all flash

# Use a fresh directory; keep the ten logs together.
bench_session=$(mktemp -d .logs/benchmarks/repeat-XXXXXX)
set -o pipefail
for bench_run in {1..10}; do
    python3 .course/ecsw-assignments-public/assignment1-chacha20/tests/test_bench-chacha20.py \
        --port /dev/ttyUSB0 --baudrate 38400 \
        2>&1 | tee "$bench_session/run-${bench_run}.txt" || break
done
```

Stop on any failure; keep failed sessions separate. Preserve the source revision, firmware and
harness hashes, compiler version, section sizes and worktree status alongside
new logs before changing or rebuilding anything. Do not mix new measurements
with this fixed historical session or relabel them with its metadata.
