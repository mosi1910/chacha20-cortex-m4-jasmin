# Implementation and optimization

## State and API

The 16 little-endian 32-bit state words contain four constants, eight key
words, one counter word, and three nonce words. The block function performs
ten column/diagonal double rounds, adds the original state modulo 2^32, and
serializes the result.

Key setup decodes the key byte by byte. IV setup sets the counter to zero and
decodes the 12-byte nonce. The stream function increments state word 12 after
each generated block, including a partial final block. It follows the supplied
interface's 32-bit arithmetic; it does not provide counter-exhaustion errors.

The course `encrypt_bytes` entry point emits keystream rather than XORing a
message. This naming is retained to preserve the original ABI and tests.

## Two output paths

| Condition | Path | Output |
| --- | --- | --- |
| Public destination address divisible by four; at least 64 bytes remain | `chacha20_block_words` | Sixteen aligned 32-bit stores directly to the caller |
| Unaligned destination, or a final short block | `chacha20_block` and buffer copy | Byte stores for exactly the requested number of bytes |

The address alignment and remaining length are public. The branch selecting
these paths does not depend on key bytes or intermediate state words.

## Register allocation

The aligned core retains words 0–7 in eight Jasmin `reg u32` variables. Words
8–15 occupy an eight-word stack array. Each quarterround loads the needed
remaining words into scratch registers and writes them back afterward.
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
can emit immediate-ROR second operands on ARM ADD/EOR instructions. The
observed lowering uses four ADDs, four EORs, and two standalone RORs per
quarterround. Three ADDs and two EORs carry folded ROR operands. Across 80
quarterrounds, this gives 400 folded rotations and 160 standalone rotations.

Memory operations use LDR/STR for aligned words and byte loads/stores for the
buffered interface. Public loops and tests use comparisons and branches. The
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

The initial reported standalone block cost was 3299.56 cycles. The final
standalone block cost was 1912.54 cycles. A 1024-byte result was not measured
for that initial baseline, so no measured end-to-end speedup ratio is claimed.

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
