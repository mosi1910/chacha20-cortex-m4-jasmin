# Security model and verification scope

## Interface and data classification

The implementation generates ChaCha20 IETF keystream. It does not authenticate
messages or implement ChaCha20-Poly1305. The assignment's `encrypt_bytes` entry
point also emits keystream; `msg_ptr` is intentionally unused.

At the top-level interface, the key and key-derived state are secret. The
destination address, nonce, and output length are public under the existing
export contract:

```text
public × public × secret × public → ()
```

All existing typed-array information-flow annotations and export signatures
are preserved. This document does not introduce new declassifications or
replace their checker semantics with different labels. Generated keystream is
the intended output; the constant-time claim concerns secret-dependent control
flow and addresses, not independence of output values from the key.

## Threat model

The software constant-time model considers an observer of execution timing,
control flow, and memory-access patterns. With the same public inputs, changing
secret key/state values must not change branch decisions or memory addresses
in the checker model. Public length and destination alignment may change the
execution path and cost; they are not hidden by this API.

Plain `jasmin-ct` passed for the existing annotations. This is a result under
the tool's supported model and assumptions, not a proof covering every
microarchitectural or physical observation. The pinned compiler warns that
its ARM support is experimental. The project does not claim resistance to
power analysis, electromagnetic analysis, fault injection, or speculative
execution attacks. It uses no speculative constant-time mechanism.

## Control flow and memory addresses

- Quarterround operations are fixed-width addition, XOR, and fixed rotations.
- The round count is fixed. Unrolling and register caching do not introduce
  secret-dependent choices.
- The aligned full-block path is selected using the public destination address
  and remaining length. Counter-independent precomputation and the dedicated
  1024-byte path are also selected using public length and alignment.
- The buffered path uses byte stores for unaligned destinations and final
  partial blocks. The copy count is derived from public length.
- Secret words are values to be processed, never table indexes or branch
  conditions. Source and generated-code changes require renewed analysis.

## Caller preconditions

Callers must provide valid readable key/nonce inputs and sufficient writable
output storage. Key and nonce are still read by the top-level setup even for
an empty output request. Treat input, output, and component-state storage as
disjoint; this project's tests do not establish an aliasing contract.

The output object and all accessed addresses must fit the 32-bit target address
space without pointer-arithmetic wrap. Compiler checks do not add runtime
allocation or pointer validation to the exported C ABI.

### Nonce and counter use

For a fixed key, do not reuse keystream positions across messages. The top-level
function resets its block counter to zero for every call, so the caller must
provide a distinct nonce for each stream under that key. The implementation
does not track nonce use or reject repetition.

For the stateful component interface, let `c` be its initial 32-bit counter and
`n` the requested length. In mathematical integer arithmetic, define:

```text
blocks = ceil(n / 64)
precondition: blocks <= 2^32 - c
next counter = (c + blocks) mod 2^32
```

The final valid counter value may be consumed. If the stored next counter then
wraps to zero, the state must not be used to generate another block under the
same key/nonce. The cipher does not return a counter-exhaustion error. The
extended test firmware enforces a limit on its own requests; that is test
validation, not a newly added cipher safeguard.

Each component call consumes a whole counter value for a partial final block
and discards its unused bytes. Consequently, concatenating arbitrary short
component calls does not generally equal one combined-length call. Use
block-aligned intermediate chunks or retain unused keystream at a higher
layer. A zero-length component call consumes no counters.

### Length arithmetic

For exactly 1024 aligned bytes, the straight-line path emits sixteen 64-byte
blocks and sets the remaining length to zero. In the general full-block loop,
`msg_len >= 64` precedes subtracting 64. In the byte
path, `take` is at most 64 and at most the remaining public length before it
is subtracted. These conditions explain why those length subtractions do not
underflow. Pointer arithmetic and counter exhaustion need their separate
preconditions above. No claim is made that every possible 32-bit length has
been proved safe.

## What has been checked

| Property | Evidence | Limit |
| --- | --- | --- |
| Software constant time | Plain `jasmin-ct` passed | Existing annotations and supported checker model |
| Original safety analysis | Both entry points passed | Configured lengths 1–256 |
| Functional correctness | Original QEMU/board suites and 708 extended QEMU cases passed | Tested cases, not an exhaustive algorithm proof |
| Output guards and alignment | Extended QEMU suite passed | Observed writes within the monitored arena; not all invalid reads/writes |
| Larger safety range | Both extended checker runs passed | Configured lengths **0–1025** |

The Jasmin safety checker reports conditions about initialization and memory
accesses under its program model, input assumptions, and calling preconditions.
It does not prove that arbitrary caller-provided addresses refer to valid C
allocations, and it does not replace functional correctness testing. A possible
safety violation is an unproved obligation to investigate, not automatically
evidence of an exploitable bug.

The wider configurations live under `verification/configs/`. They retain the
original configuration schema and expand only the public length intervals.
Original course configurations remain unchanged. Both entry points have now passed the separate 0–1025 checks.
Current evidence is preserved in [EXP34_P logs](evidence/exp34p/) and, for v1.1.0, [EXP23 logs](evidence/exp23/); the earlier
`docs/evidence/extended-safety/` directory belongs to v1.0.0.

## Other limits

There is no explicit key/stack zeroization in this implementation. The project
does not establish resistance to memory disclosure, malicious firmware, or
physical access. Key lifetime, nonce generation, authentication, and system
integration remain responsibilities of the surrounding application.

The recorded 1024-byte timing is a mean of ten batch averages for aligned output on the stated
board/configuration. It is not a worst-case bound or an unaligned-output timing
claim. Benchmark firmware and extended correctness firmware are separate.
