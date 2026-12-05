# Repeated STM32F407 benchmark results

Ten consecutive batches of 100 calls per operation; one flashed firmware image.

| Operation | Mean cycles/call | Median | Sample SD | Min | Max | Mean cycles/byte |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| block, 64 B | 1912.540000 | 1912.540000 | 0.000000 | 1912.540000 | 1912.540000 | 29.883437 |
| keystream, 64 B | 1880.560000 | 1880.520000 | 0.126491 | 1880.520000 | 1880.920000 | 29.383750 |
| keystream, 128 B | 3412.520000 | 3412.520000 | 0.000000 | 3412.520000 | 3412.520000 | 26.660312 |
| keystream, 256 B | 6476.520000 | 6476.520000 | 0.000000 | 6476.520000 | 6476.520000 | 25.298906 |
| keystream, 1024 B | 24860.598000 | 24860.520000 | 0.164506 | 24860.520000 | 24860.920000 | 24.277928 |

Every recorded 1024-byte batch average is below 25,000 cycles. The largest is 24860.92 cycles/call.
This is not an individual-call worst-case bound. Zero SD in some groups describes recorded batch totals only.

Whole-firmware sections: text 18,440 B; data 136 B; BSS 5,420 B. Stack usage was not measured.

Source SHA-256: `d46a20458c9bad8b6509d0f8979a578d782199dbddfcd640a13c689623723e84`.
Measured repository commit: `d6f2cbe8294d251f7bed6d3cfc2e0a95c39f86ee`.
