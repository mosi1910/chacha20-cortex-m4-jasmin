# AI assistance

This project was developed through substantial AI-assisted iteration. The
author ran the compiler, checks, emulator, board tests, and benchmarks, and
reported the results to guide subsequent changes.

## OpenAI ChatGPT

ChatGPT drafted and revised complete Jasmin functions and files for the
quarterround, rounds, block operation, key and nonce setup, and keystream
generation. Assistance included compiler errors, test failures, information-flow
and safety diagnostics, and implementation explanations.

Optimization assistance covered direct aligned output, register caching,
folded rotate operands, inlining, unrolling, fused initialization/feed-forward,
and explicit fixed-index accesses to help the safety checker. ChatGPT also
helped extend the benchmark to 1024 bytes, correct test-runner exit statuses,
and prepare documentation and this standalone repository's tooling.

Supplementary Python models and local tooling fixtures were used during
development. They do not replace the native compiler and board checks.

## Anthropic Claude

Claude did not write the Jasmin implementation. It helped set up the development
environment, including Nix, OpenOCD, flashing, and UART wiring; interpret
compiler, checker, test, and benchmark output; analyze cycle measurements;
and review diffs and packaging steps. It suggested `inline fn quarterround`
after generated assembly showed calls, and prepared prompts for ChatGPT.
