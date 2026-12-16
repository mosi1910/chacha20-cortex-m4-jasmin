# Implementation and optimization

## State and API

The 16 little-endian 32-bit state words contain four constants, eight key
words, one counter word, and three nonce words. The block function performs
ten column/diagonal double rounds, adds the original state modulo 2^32, and
serializes the result.

Key setup reads eight little-endian words from the key; IV setup sets the
counter to zero and reads three little-endian nonce words. The setup functions use typed
word accesses at fixed byte offsets. The stream function increments state word 12 after
each generated block, including a partial final block. It follows the supplied
interface's 32-bit arithmetic; it does not provide counter-exhaustion errors.

The course `encrypt_bytes` entry point emits keystream rather than XORing a
message. This naming is retained to preserve the original ABI and tests.

## Optimized stream core

- A cached block core for streams of at least 128 bytes: rows a, b and d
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

Key-dependent values are processed using addition, XOR and fixed rotations.

## Output paths

| Condition | Path | Output |
| --- | --- | --- |
| Request of at least 128 bytes | `chacha20_blocks_cached` | All full blocks: two per loop pass, then an odd last one, reusing the counter-independent first-round values |
| Request of 64–127 bytes | `chacha20_block_words` | One full block of word stores |
| A final short block | `chacha20_block` and buffer copy | Words, then single bytes, for exactly the requested number of bytes |

The word stores are marked `#unaligned` and accept any output address. The
Cortex-M4 handles them in hardware unless `UNALIGN_TRP` is set. The address and
the remaining length are public. The branch selecting these paths does not depend on key bytes or intermediate state words.

## Register allocation

The stream core `chacha20_blocks_cached` keeps rows a, b and d (twelve words) in
registers and moves row c through two more. The return address is saved on the
stack so that the link register is free. The rest of this section describes the
single-block functions, which use an older plan.

They retain words 0–7 in eight Jasmin `reg u32` variables. Words
8–15 occupy an eight-word stack array. Quarter-round scheduling forwards selected words across round boundaries,
avoiding some stack round trips. The cached core loads initial words at first
use and fuses final diagonal groups with output.
The output pointer is saved to a stack slot during the round core to reduce
register pressure. Initial cached words are loaded directly from the input;
their final values go directly into feed-forward and output.

These are variable lifetimes, not hard-coded bindings to ARM register names.
The compiler chooses physical registers. Generated assembly must be inspected
when changing scheduling or inlining because additional live pointers can
make allocation fail or introduce spills.

## Quarterround and ARM instructions

Jasmin's `>>r` denotes a 32-bit rotate right. The ChaCha left rotations by
16, 12, 8, and 7 correspond to right rotations by 16, 20, 24, and 25.

The optimized quarterround delays materializing rotated values so the compiler
can emit immediate-ROR second operands on ARM ADD/EOR instructions. The standalone quarter-round uses four ADDs, four EORs and two standalone
RORs in the observed historical lowering. EXP23's internal variants leave
final rotations of b and d pending, fold them into subsequent operands, and
fold the last rotations into feed-forward. The cached path also skips three
precomputed quarter-rounds per block. The historical instruction counts do
not describe the new core.

Memory operations use LDR/STR for words and byte loads/stores for the last one
to three bytes. Public loops and tests use comparisons and branches. The
implementation does not rely on multiplication or UMAAL/UMLAL intrinsics.

## Optimization sequence

| Step | Change | Work removed or reduced |
| --- | --- | --- |
| 1 | Fuse feed-forward with serialization; inline quarterround | Separate state pass and quarterround call overhead |
| 2 | Direct full-block output | Temporary-buffer copy on the aligned path |
| 3 | Inline column/diagonal rounds; cache words 0–3 | Calls and repeated state transfers |
| 4 | Fold rotations into ADD/EOR operands | Two explicit instructions per quarterround |
| 5 | Cache words 0–7 | Further loads and stores |
| 6 | Unroll fixed-size copy/output loops | Index updates, comparisons, and branches |
| 7 | Unroll ten double rounds | Round-loop control |
| 8 | Fuse register initialization and final feed-forward | Redundant transfers through the working array |
| 9 | Make fixed initialization and buffered accesses explicit | Safety-checker uncertainty about initialization and bounds |

The table above describes the first published implementation, v1.0.0. The later
releases changed the streaming path:

| Release | Change | 1,024 bytes (cycles) |
| --- | --- | ---: |
| v1.1.0 (EXP23) | Deferred rotations, counter-independent precomputation, fewer stack round trips | 19,900.61 |
| v1.2.0 (EXP34_P) | New block core with rows a, b and d in registers; grouped loads | 13,981.52 |
| v1.3.0 (EXP46) | Loads and stores ordered by measured cost; two blocks per loop pass | 13,204.53 |
| v1.3.1 (EXP47) | Word stores at any output address; faster odd and partial last blocks | 13,200.53 |

Each step and the rejected experiments are in the
[optimization history](optimization-history.md).

## Constant-time argument

Secret values participate in fixed-width additions, XORs, and rotations. They
are never used as array indexes or branch conditions. Round counts are fixed;
stream loops and the tail length depend on public length. Word and byte
addresses use public pointers and public offsets. Existing `#[ct = "..."]`
annotations and export signatures are preserved, and plain `jasmin-ct` passed.

The constant-time checker and memory-safety checker establish different
properties. Neither result by itself proves the algorithm matches all RFC
inputs; the supplied vectors and randomized tests provide separate evidence
of functional correctness.
