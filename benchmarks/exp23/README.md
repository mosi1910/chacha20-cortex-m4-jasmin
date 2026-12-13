# EXP23 repeated hardware benchmark

Ten successful 100-call batches per operation (1,000 calls per operation), recorded on STM32F407. All ten 1,024-byte batch averages are below 20,000 cycles.

| Operation | Mean cycles/call | Median | Sample SD | Min | Max | Cycles/byte |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| block, 64 B | 1964.540000 | 1964.540000 | 0.000000 | 1964.540000 | 1964.540000 | 30.695937 |
| keystream, 64 B | 1567.530000 | 1567.530000 | 0.000000 | 1567.530000 | 1567.530000 | 24.492656 |
| keystream, 128 B | 2701.530000 | 2701.530000 | 0.000000 | 2701.530000 | 2701.530000 | 21.105703 |
| keystream, 256 B | 5179.530000 | 5179.530000 | 0.000000 | 5179.530000 | 5179.530000 | 20.232539 |
| keystream, 1024 B | 19900.606000 | 19900.530000 | 0.160222 | 19900.530000 | 19900.910000 | 19.434186 |

The 1,024-byte mean is 19,900.606 cycles; the largest batch average is 19,900.91. These are not individual-call worst-case bounds. Zero sample SD means the recorded batch averages are identical.

[Raw logs and recorded source identity](raw/EXP23-benchmarks-cxDzr9/) · [Batch CSV](batches.csv) · [Summary CSV](summary.csv) · [Report and provenance](report.json)

The uploaded archive contains the ten runner logs, recorded repository commit and source checksum. The checksum matches the published EXP23 manifest. Firmware binary, compiler log, harness hashes and worktree status were not included; the archive alone cannot establish binary identity. The historical baseline and original A/B/A comparison remain separate.

## EXP23 at other lengths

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

[Optimization history](../../docs/optimization-history.md) ·
[EXP23 hardware logs](../../docs/evidence/exp23/EXP23-board.txt) ·
[A/B/A results](../../docs/evidence/exp23/results-1024.txt) ·
[Historical benchmark analysis and methodology](../README.md)

![Baseline vs EXP23 mean cycles](performance.svg)
