# First correct version

The first implementation that passed the course correctness tests generated
1,024 bytes of keystream in **61,818.55 cycles** on the STM32F407G-DISC1. It
processed every block with loops and byte-by-byte serialization; v1.0.0 was the
first published release.

| File | Contents |
| --- | --- |
| [chacha20.jazz](chacha20.jazz) | Source backup of that version |
| [source.sha256](source.sha256) | Its SHA-256 |
| [board-benchmark.txt](board-benchmark.txt) | Board build, flash and benchmark output |

The benchmark was re-measured on 2026-12-11 with the same course harness and
clock settings as the later versions. The log itself carries no source hash:
the backup was saved by the same Kali command that built and benchmarked it,
which is how the log is tied to this source. This version was never released
and is kept only as the starting point for the optimization history.
