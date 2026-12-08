# Additional safety-checking configurations

The two JSON files extend the supplied checker configuration syntax to public
lengths **0–1025**, including zero, the 1024-byte benchmark size, and the 1025-byte
boundary case. They add no pointer, counter, or secret-value restrictions and
do not modify the original configurations in the pinned course checkout.

Run in the existing pinned Nix environment, from the project root:

```bash
make check-safety-extended
```

This checks both `crypto_stream_chacha20_ietf` and
`test_chacha20_encrypt_bytes`. Both passed for 0–1025 with exit status zero
and an explicit `No Safety Violation` result. The current [EXP23 checker log](../docs/evidence/exp23/check-safety-extended.txt)
and [source checksum](../docs/evidence/exp23/source.sha256) document the
optimized source. The historical [v1.0.0 report](../docs/evidence/extended-safety/report.json)
and per-entry logs identify the original checked source and configurations. A later source or configuration
change requires a new run; changing the interval alone is not evidence of safety.

The runner preserves full output under `.logs/security/extended-safety/` and
writes `report.json`. For each entry point, it records the configuration hash,
source hash, checker exit status, and result. A pass requires exit status zero
and the checker's explicit `*** No Safety Violation` marker. Either an unproved
obligation or a tool error makes the target return nonzero. Both entry points
are attempted so their results are available even if one is unproved.

The report records the source/configuration/runner hashes and repository HEAD.
HEAD may predate uncommitted verification files; hashes identify the actual
inputs used. The result is invalidated if the source or a configuration changes
during checking. These records are analysis evidence, not signed attestations.

To capture the overall transcript as well:

```bash
mkdir -p .logs/security
set -o pipefail
make check-safety-extended 2>&1 | tee .logs/security/extended-safety.txt
```

The analyzer may use a CPU core without producing new output for several
minutes. Interrupting a run records it as interrupted, not passed. There is no
automatic timeout that would silently turn an incomplete analysis into success.

Keep the earlier 1–256 evidence. If the wider analysis is unproved, investigate
its specific obligations and document the narrower established result. Do not
shrink the interval or add assumptions just to obtain a passing status while
continuing to claim coverage of 0–1025.

This step does not edit the Jasmin implementation, its information-flow
annotations, export signatures, or the extended correctness harness.
