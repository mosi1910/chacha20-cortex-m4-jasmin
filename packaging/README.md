# Verification image

The Linux amd64 image checks the source from `v1.1.0`. Its pinned Nix
environment and prepared course harness are included. Run it with
`--network none` to reproduce the offline checks.

- `verify`: compile, check constant time, and run reference and QEMU tests.
- `verify-full`: also run the original and extended memory safety checks.
- `bench-emulated /evidence/emulated.json`: compare `v1.0.0` with `v1.1.0`
  using the same measurement harness. Both versions must match the OpenSSL
  reference. Two runs per version must return identical instruction counts.

The emulator counts guest instructions for 64, 128, 256, and 1024 bytes
with aligned and offset-one destinations. It does not measure STM32 cycles.
For hardware cycles, check out the release and use the physical-board
benchmark documented in the repository.
