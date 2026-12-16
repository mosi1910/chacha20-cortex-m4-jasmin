# Extended correctness tests

This separate C firmware links the current Jasmin source and calls the real
exported ARM routines under QEMU. The host compares every returned output byte
with OpenSSL, not the course Python implementation. No physical board is
flashed by the default target.

## Run

From the project root, in the pinned course Nix environment:

```bash
command -v openssl
make test-extended-qemu
```

If the host lacks OpenSSL, install its command-line package on Kali with
`sudo apt install openssl`. It is a required oracle, not an optional test that
can silently skip. Its exact version is printed and saved in the result.

To capture evidence with the test's exit status intact:

```bash
mkdir -p .logs/extended
set -o pipefail
make test-extended-qemu 2>&1 | tee .logs/extended/output.txt
```

The host writes `.logs/extended/report.json` with status, case counts, seed,
OpenSSL version, source/firmware SHA-256, course revision, repository commit,
and the first failing case if applicable. The commit identifies HEAD; the
source hash identifies the actual source, including uncommitted changes.

## Coverage

The default seed is 8439 and the default suite contains **708** target calls:

- 480 cases: twenty lengths, offsets 0–3, three key/nonce patterns, and both
  exported streaming interfaces.
- Four RFC 8439 block-vector cases through the component interface at counter 1.
- 24 counter cases, including consuming the last valid 32-bit counter.
- 200 cases from 100 reproducible random key/nonce/length inputs, each tested
  through both streaming interfaces. Random-case offsets cycle through 0–3.

Lengths are 0, 1, 2, 3, 4, 63, 64, 65, 127, 128, 129, 255, 256, 257, 511,
512, 513, 1023, 1024, and 1025. Zero length is deliberately exercised as a
behavioral test of this implementation, beyond the original harness limits.

Every case checks the returned alignment, key/nonce integrity, and every byte
outside the requested output interval within a bounded arena. There are at
least 32 guard bytes on each side; guards vary with position and case number.
For `encrypt_bytes`, it also checks the counter after `ceil(length/64)` blocks
and verifies that the other 15 state words remain unchanged. A zero-length
component call must leave the entire state unchanged.

## Reference mapping

OpenSSL's raw ChaCha20 accepts a 16-byte IV. Its documented counter/nonce split
differs from IETF ChaCha20. Passing `LE32(counter) || nonce[12]` initializes the
same four ChaCha state words. This produces the same stream while the low
32-bit counter does not wrap and then generate another block. The test refuses
requests beyond that limit, and first verifies the mapping against the supplied
RFC block vector. See the [OpenSSL documentation](https://docs.openssl.org/3.5/man3/EVP_chacha20/).
The tests do not claim equivalence beyond this bounded mapping.

## Scope and status

These are functional tests, not an extension of the existing memory-safety
proof and not a power/EM side-channel assessment. Guard bytes detect observed
writes inside the monitored arena; they do not prove absence of all invalid
reads or writes. Counter-exhaustion requests are rejected by the test harness,
not by a newly added error-return mechanism in the cipher.

The test firmware is separate from the benchmark firmware. Do not compare its
code layout or timing with the existing benchmark results. Neither course
correctness transport nor the benchmark handler is enlarged by this suite.

All 708 default cases passed against the compiled ARM implementation under
QEMU in the pinned environment. Host checks also exercised the reference
mapping, protocol, and injected-failure detection. Current EXP47 QEMU evidence is [here](../docs/evidence/exp47/test-extended-qemu.txt); EXP46 evidence is [here](../docs/evidence/exp46/test-extended-qemu.txt); EXP34_P evidence is [here](../docs/evidence/exp34p/test-extended-qemu.txt); EXP23 evidence is [here](../docs/evidence/exp23/test-extended-qemu.txt).
The earlier evidence remains under `docs/evidence/extended/`. EXP23 additionally
passed [24 hardware boundary tests](../docs/evidence/exp23/EXP23-board-boundaries-38400.txt)
for lengths 1023–1025, offsets 0–3 and both streaming entry points.

[`board_boundary.py`](board_boundary.py) runs the same boundary cases on the
STM32F407G-DISC1 through the extended board firmware: lengths 1023–1025,
offsets 0–3, both entry points and all three key/nonce patterns, 72 cases, each
compared with OpenSSL. It refuses to run unless the firmware was built from the
current `src/chacha20.jazz`. EXP47, EXP46 and
EXP34_P passed all 72 ([EXP47 runs](../docs/evidence/exp47/board-boundaries.txt),
[EXP46 runs](../docs/evidence/exp46/board-boundaries.txt),
[EXP34_P excerpt](../docs/evidence/exp34p/board-boundaries-excerpt.txt)). A
serial adapter that drops characters can make single cases fail; see the
[verification record](../docs/verification.md#failed-cases-in-the-board-boundary-runs).
