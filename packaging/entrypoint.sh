#!/bin/sh
set -eu
cd /opt/project

case "${1:-verify}" in
  verify)
    exec nix develop --offline /opt/dev --command \
      make compile check-ct test-reference test-qemu test-extended-qemu
    ;;
  verify-full)
    exec nix develop --offline /opt/dev --command \
      make compile check-ct test-reference test-qemu test-extended-qemu \
      check-safety check-safety-extended
    ;;
  bench-emulated)
    shift
    exec nix develop --offline /opt/dev --command \
      python3 /opt/package/bench_emulated.py "${1:-/evidence/emulated.json}"
    ;;
  *)
    printf 'Usage: verify | verify-full | bench-emulated [report-path]\n' >&2
    exit 2
    ;;
esac
