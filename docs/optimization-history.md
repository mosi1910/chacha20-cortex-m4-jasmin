# ChaCha20 optimization history

The timings below are for generating 1,024 bytes of ChaCha20 IETF keystream
on STM32F407. The version names identify development milestones. The historical
rows are recorded measurements, not controlled estimates of each change in
isolation. The final A/B/A comparison is preserved in the evidence directory.

| Milestone | Cycles / 1,024 bytes | Saving vs. previous row | Change |
| --- | ---: | ---: | --- |
| `FINAL` | 24,860.52 | — | Published baseline for this optimization series. |
| `FINAL2` | 24,668.53 | 191.99 | Load key and nonce words directly instead of assembling them byte by byte. |
| `FINAL3` | 23,501.51 | 1,167.02 | Defer the final rotation of `b` and fold it into later operands. |
| `FINAL4` | 22,397.51 | 1,104.00 | Defer and fold the corresponding rotation of `d`. |
| `FINAL5` | 21,501.52 | 895.99 | Precompute the first column-round work that does not depend on the block counter. |
| `FINAL6` / `EXP9` | 21,214.52 | 287.00 | Forward `d` from `C3` to `D0` without a stack round trip. |
| `FINAL7` / `EXP10` | 21,002.54 | 211.98 | Fold eight final rotations into feed-forward additions. |
| `FINAL8` / `EXP12` | 20,701.52 | 301.02 | Run `C2` first in the next column round and forward `d` from `D3`. |
| `EXP13` | 20,669.52 | 32.00 | Use fixed output offsets and advance the pointer once per block. |
| `EXP18` | 20,269.52 | 400.00 | Load eight initial words at first use, removing their initial stack round trips. |
| `EXP21C` | 20,061.52 | 208.00 | Write each final diagonal group's output directly and match the boundary's stack stores and loads. |
| `EXP22B` | 20,059.53 | 1.99 | Reuse the counter loaded for feed-forward, removing the separate caller load. |
| `EXP23` | **19,900.53** | **159.00** | Use 16 straight-line block calls for exactly 1,024 bytes with aligned output. |

The overall reduction from the published baseline is **4,959.99 cycles
(19.95%)**. In the final same-session comparison, the baseline measured
**20,059.53** both before and after the candidate, which measured **19,900.53**.
That comparison measures **159 cycles (0.79%)** of improvement at the final step.

## Repeated EXP23 measurement

The subsequent ten-batch session measured a mean of 19,900.606 cycles per
1,024-byte call (range 19,900.53–19,900.91; sample SD 0.160222). All ten batch
averages were below 20,000 cycles. This session is independent of the historical
milestone table and final A/B/A comparison. See the
[repeated benchmark results](../benchmarks/exp23/README.md).

## Experiments not adopted

Register caching and broader stack-access changes in `EXP14C` reduced the
instruction count but slowed the hardware benchmark. The additional forwarding
schedules in `EXP15` and `EXP17` did not compile under register allocation.
The single-pointer layout in `EXP16` and inlining in `EXP20` were slower on
hardware. Early fused-output variants failed compilation or correctness tests;
`EXP21C` is the passing version retained in the final implementation.

## Verification

The exact `EXP23` source passed constant-time checking, the regular QEMU
suite, all 708 extended QEMU cases, and both extended safety checks for public
lengths 0–1,025 bytes. The exact `EXP23` source also passed the standard hardware correctness
suite and 24 additional checks against OpenSSL on STM32F407. These cover
lengths 1,023–1,025, output offsets 0–3, and both keystream entry points.
The harness checks guard bytes and input integrity, and verifies the updated
counter for the stateful entry point.

The [evidence directory](evidence/exp23/) contains the final A/B/A board logs,
test and checker output, and a SHA-256 manifest for the published source.
Copied logs have local workspace paths replaced and trailing whitespace removed.

Verify the published source from the repository root:

    sha256sum -c docs/evidence/exp23/source.sha256
