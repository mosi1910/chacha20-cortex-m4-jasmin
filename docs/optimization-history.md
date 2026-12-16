# ChaCha20 optimization history

The timings below are for generating 1,024 bytes of ChaCha20 IETF keystream
on STM32F407. The version names identify development milestones. The historical
rows are recorded measurements, not controlled estimates of each change in
isolation. The final A/B/A comparison is preserved in the evidence directory.

| Milestone | Cycles / 1,024 bytes | Saving vs. previous row | Change |
| --- | ---: | ---: | --- |
| `FINAL` | 24,860.52 | - | Published baseline for this optimization series. |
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

## After EXP23: the v1.2.0 block core

The second series kept the function structure and the course interface and
rewrote the aligned block core. Values are cycles for one 1,024-byte call,
each a 100-call batch average on the same board.

| Milestone | Cycles / 1,024 bytes | Change |
| --- | ---: | --- |
| `EXP23` | 19,900.53 | Starting point (v1.1.0). |
| `EXP24` | 16,849.52 | Keep rows a, b and d in registers; row c uses one register. |
| `EXP25` | 14,559.52 | Store the return address on the stack, freeing the link register so row c uses two registers. |
| `EXP27` | 14,014.53 | Group loads back to back; isolated loads cost noticeably more on this board. |
| `EXP29` | 14,096.53 | Move the block loop into the cached function with a 13-word counter-independent cache. |
| **`EXP34_P`** | **13,981.52** | Safety-clean cache handling and a function placement that avoids a layout penalty. **Released as v1.2.0.** |
| `EXP35_W` | 13,776.53 | Reorder local function definitions to place the hot loop favourably. |
| `EXP36_W` | 13,750.52 | Group key and nonce loads; copy the state and precompute column by column. |
| `EXP37_A_KIN_W` | 13,671.53 | End-pointer loop condition, head words kept in registers, inlined setup and stream functions. |
| `EXP38_H_P0` | 13,660.53 | Inline the block loop into the entry points. Published as [experimental](../experimental/exp38/README.md). |

EXP34_P reduces the EXP23 time by **5,919.01 cycles (29.74%)**. EXP38_H_P0
reaches 6,240.00 cycles (31.36%), but its safety analysis did not complete: it
needed more than 7.6 GB of memory and ran for more than 3 hours 50 minutes
without finishing. Versions after EXP34_P were therefore not released as the
verified source.

The steady-state block costs about 840 cycles. That matches a simple count
from the generated loop: about 630 ADD/EOR instructions, 73 loads and 58
stores, with each load costing about two cycles, each store and ALU operation
about one, and no spills or moves.

### Code placement

Identical loop code ran about 20 cycles per block slower (about 300 cycles
per 1,024 bytes) depending only on its flash address. A 2-byte shift of the
loop flipped between the two states, while a 4-byte shift did not. Several
experiments were therefore measured in both placements before being judged.
The cause has not been established.

### Experiments not adopted

- `EXP26` interleaved loads with arithmetic and was slower than grouping them.
- `EXP28` and two of the `EXP30` precomputation variants did not help in the
  placement in which they were measured.
- `EXP30_BC` was fast but failed the safety checker, because Jasmin arrays are
  values: reusing a renamed copy of the cache left the original uninitialized.
  `EXP31` to `EXP34` fixed this.
- A variant that fused key and nonce setup into one function measured
  13,653.52 cycles but changed the interface structure and was not adopted.

### Verification

The [EXP34_P evidence](evidence/exp34p/) contains a complete software rerun
of the v1.2.0 source and a SHA-256 manifest. To verify it, check out the
`v1.2.0` tag and run:

    sha256sum -c docs/evidence/exp34p/source.sha256

## After v1.2.0: the v1.3.0 stream loop

The third series kept the interface, the state layout and the block core's
register plan. It changed how the loop around the core is written and the order
of loads and stores inside it. Values are cycles for one 1,024-byte call.

| Milestone | Cycles / 1,024 bytes | Change |
| --- | ---: | --- |
| `EXP34_P` | 13,981.52 | Starting point (v1.2.0). |
| `EXP44` | 13,366.52 | Loop on the remaining length, inlined setup functions, and loads and stores ordered by measured cost. |
| `EXP45` | 13,298.52 | Setup before the loop leaves the ten words the loop needs first in registers. |
| **`EXP46`** | **13,204.53** | Two blocks per loop pass, so loop control and reloads are paid half as often. **Released as v1.3.0.** |

EXP46 is **776.99 cycles (5.56%)** below EXP34_P.

### Keeping the safety checker usable

EXP38_H_P0 compared the output pointer with an end address, and its safety
analysis did not finish. The same kind of core with a loop on the remaining
length (`while (len >= 128)`) is analyzed in about one and a half hours per
range with little memory. This is why EXP46 passes the check that the slower
experiment could not complete.

### What it costs

- A last single block after the pairs takes the older block function. Streams
  with an odd number of full blocks pay for this: 192 bytes went from 2,833 to
  3,260 cycles and 320 bytes from 4,569 to 4,882.
- The assembled code grew from 9,650 to 13,044 bytes, because the loop body
  holds two blocks.
- An unaligned destination still uses the byte path.

### Experiments not adopted

- `EXP43` stored output after advancing the pointer, with negative offsets. The
  safety checker rejected it; `EXP44` stores before advancing.
- Four blocks per loop pass measured 13,203.54 cycles, one cycle better than
  two, for much more code.
- Inlining the stream loop into both entry points was slower (13,487 or more).

### Verification

The [EXP46 evidence](evidence/exp46/) holds the complete logs and a SHA-256
manifest. To verify it, check out the `v1.3.0` tag and run:

    sha256sum -c docs/evidence/exp46/source.sha256

## v1.3.1: any address and any length

`EXP47` keeps the two-block loop of EXP46 and removes the slow cases around it.
The 1,024-byte benchmark barely moves (13,204.53 to **13,200.53** cycles); the
gain is everywhere else.

| Change | Example | v1.3.0 | v1.3.1 |
| --- | --- | ---: | ---: |
| Word stores that accept any address, so the byte path for unaligned output is gone | 1,024 B, unaligned | 38,325 | 13,987 |
| An odd last block stays in the cached core | 192 B, aligned | 3,260 | 2,711 |
| The final partial block is copied by words, then bytes | 1,023 B, aligned | 15,372 | 14,019 |

These values come from the [cycle-counter harness](evidence/exp47/lengths-and-offsets.txt).
The cost is code size: 13,044 bytes became 18,746.

### A safety violation found on the way

The first draft of EXP47 passed every functional test, but the safety checker
reported two possible violations in the copy of the partial block. The loop
counted the remaining length down while the index went up, and the checker could
not relate the two, so it could not show that the index stays inside the
64-byte buffer. The released loop compares the index with the length directly.
The checker proves it, and it is also one cycle faster.

The [EXP47 evidence](evidence/exp47/) holds the complete logs. Verify the
published source from the repository root:

    sha256sum -c docs/evidence/exp47/source.sha256
