# Preparing board builds

A fresh dependency checkout may have no generated
`libopencm3/stm32/f4/nvic.h`. The course build can compile `main.c` before its
link-time dependency builds libopencm3, producing a missing-header error.
This happened before the first attempted repeated benchmark session flashed
firmware. That failed session contributes no timing samples.

The project hardware targets now build libopencm3 first:

```bash
make PLATFORM=stm32f4discovery SERIAL_PORT=/dev/ttyUSB0 test-board
make PLATFORM=stm32f4discovery SERIAL_PORT=/dev/ttyUSB0 bench-board
```

Both commands **flash** the board. To prepare only the dependency and board
library, without connecting, flashing or accessing a board:

```bash
make prepare-board PLATFORM=stm32f4discovery
```

`prepare-board` uses validation mode. For the 1024-byte benchmark mode:

```bash
make prepare-benchmark
make board-library PLATFORM=stm32f4discovery
```

`board-library` runs `make -C .course/ecsw-assignments-public/common/libopencm3
TARGETS=stm32/f4`. It requires an already prepared checkout and the ARM compiler.
The `board` platform maps to the course's `stm32/l4` family; the published
measurements in this project are exclusively from `stm32f4discovery`.
Other platform names are rejected by this hardware-only helper.

This change affects build order in the standalone project Makefile. It does
not patch the upstream Makefile, change compiler flags, change the Jasmin
source, or add board dependencies to software-only CI targets. The underlying
manual STM32F4 library build succeeded before the recorded ten-run session.
The wrapper ordering and failure propagation were checked with host fixtures.
`make prepare-board PLATFORM=stm32f4discovery` subsequently completed on the
author's machine without flashing. It reused the already prepared library and
is evidence for the build-only wrapper, not a fresh-checkout hardware test or
a new run of the flashing wrappers.

For direct original-harness commands that bypass the project wrappers, prepare
the library first too. A missing header is a dependency-generation issue; do
not create an empty header or remove the NVIC include to bypass it.
