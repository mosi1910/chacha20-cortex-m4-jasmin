# Experimental: EXP38_H_P0

**This is not the verified source.** The released and fully checked
implementation is [src/chacha20.jazz](../../src/chacha20.jazz). Since v1.3.0
(EXP46, 13,204.53 cycles) it is also faster than this experiment, which is kept
for reference. The comparison below is with v1.2.0, the release it was based on.

| | EXP34_P (v1.2.0) | EXP38_H_P0 (this directory) |
| --- | ---: | ---: |
| 1,024 B, aligned (cycles) | 13,981.52 | **13,660.53** |
| Cycles/byte | 13.65 | 13.34 |
| Reduction vs EXP23 | 29.74% | 31.36% |
| Memory safety analysis | Passed, 1–256 and 0–1,025 B | **Not completed** |

Source SHA-256: `c9268b912ad89580ec000d6fe36b97762fc49407b23884ce8a12e553a9882b90`

    sha256sum -c experimental/exp38/source.sha256

## What changed from EXP34_P

EXP38_H_P0 keeps the EXP34_P block core and adds, in order:

- `EXP35_W`, `EXP36_W`: function reordering for a favourable hot-loop placement,
  grouped key and nonce loads, and column-by-column state copy and precompute.
- `EXP37_A_KIN_W`: an end-pointer loop condition, head words kept in registers,
  and inlined key setup, IV setup and stream functions.
- `EXP38_H_P0`: the block loop inlined into the entry points.

See the [optimization history](../../docs/optimization-history.md#after-exp23-the-v120-block-core).

## Results

| Check | Result | Evidence |
| --- | --- | --- |
| Plain constant time | Passed | [ct.txt](evidence/ct.txt) |
| Course QEMU correctness | Passed | [qemu.txt](evidence/qemu.txt) |
| Extended differential tests | 708 cases passed under QEMU | [log](evidence/test-extended-qemu.txt), [report](evidence/extended-correctness-report.json) |
| Hardware boundary tests | 72 cases passed | [run](evidence/EXP38-board-boundaries-38400.txt); an earlier run lost one case to a serial-link error: [71 of 72](evidence/EXP38-board-boundaries-run1-71of72.txt) |
| Hardware performance | 64 B: 1,532.53; 128 B: 1,900.53; 256 B: 3,580.53; 1,024 B: 13,660.53 cycles | [board log](evidence/EXP38-board-benchmark.txt), [placement variants](evidence/exp38-variants.txt) |
| Memory safety, 1–256 and 0–1,025 B | **Not completed** | [attempts](evidence/safety-attempts.txt) |

Benchmark values are single 100-call batch averages. The standalone block
function measured 1,936.54 cycles.

## Why the safety analysis did not complete

The Jasmin safety checker is an abstract interpreter. For this source it ran
out of memory twice at about 7.6 GB on a 7.7 GB Kali VM, and on a 24 GB
Apple Silicon Mac the first of four analyses was still running after 3 hours
50 minutes with a peak memory footprint of 22.6 GB, when it was stopped. For
comparison, EXP34_P completes both original analyses in about 49 minutes and
both extended analyses in about 86 minutes on the 7.7 GB VM.

The likely cause is that the inlined functions and the end-pointer loop
relation enlarge the state the analyser tracks; this has not been measured.
An incomplete analysis is not evidence of a safety violation, but no safety
claim is made for this source. It needs a machine with more memory and a
longer time limit than hosted CI provides.

## Trying it

Copy the file over `src/chacha20.jazz` in a local clone and run the usual
checks from the main [README](../../README.md#build-and-reproduce). Expect
`check-safety` to need well over 24 GB of memory and several hours.
