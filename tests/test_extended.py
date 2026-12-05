#!/usr/bin/env python3
"""Differential tests of compiled ARM firmware; no course Python oracle used."""

import argparse
from collections import Counter
from dataclasses import dataclass
from datetime import datetime, timezone
import hashlib
import importlib.util
import json
from pathlib import Path
import random
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
COURSE = ROOT / ".course/ecsw-assignments-public"
LENGTHS = (0, 1, 2, 3, 4, 63, 64, 65, 127, 128, 129, 255, 256, 257,
           511, 512, 513, 1023, 1024, 1025)
RFC_KEY = bytes(range(32))
RFC_NONCE = bytes.fromhex("000000090000004a00000000")
RFC_BLOCK = bytes.fromhex(
    "10f1e7e4d13b5915500fdd1fa32071c4c7d1f4c733c068030422aa9ac3d46c4e"
    "d2826446079faa0914c2d705d98b02a2b5129cd1de164eb9cbd083e8a2503c4e"
)


class TestFailure(RuntimeError):
    pass


@dataclass(frozen=True)
class Case:
    group: str
    mode: str
    length: int
    offset: int
    key: bytes
    nonce: bytes
    counter: int = 0


def reference(key, nonce, length, counter=0, openssl="openssl"):
    if len(key) != 32 or len(nonce) != 12 or not 0 <= length <= 1025:
        raise ValueError("Invalid reference input")
    if not 0 <= counter < 2**32 or (length + 63) // 64 > 2**32 - counter:
        raise ValueError("Counter exhaustion is outside the reference mapping")
    # OpenSSL raw ChaCha20 accepts a 16-byte IV. The four state words are
    # identical to IETF ChaCha20 for this mapping until the low counter wraps.
    iv = counter.to_bytes(4, "little") + nonce
    result = subprocess.run(
        [openssl, "enc", "-chacha20", "-K", key.hex(), "-iv", iv.hex()],
        input=bytes(length), capture_output=True, timeout=15,
    )
    if result.returncode or len(result.stdout) != length:
        raise TestFailure("OpenSSL reference failed: " + result.stderr.decode(errors="replace"))
    return result.stdout


def oracle_self_test(openssl):
    if reference(RFC_KEY, RFC_NONCE, 64, 1, openssl) != RFC_BLOCK:
        raise TestFailure("OpenSSL IV mapping failed the supplied RFC 8439 block vector")
    if reference(RFC_KEY, RFC_NONCE, 0, 0, openssl) != b"":
        raise TestFailure("OpenSSL empty-output self-test failed")


def cases(seed, random_cases):
    rng = random.Random(seed)
    patterns = ((bytes(32), bytes(12)),
                (RFC_KEY, RFC_NONCE),
                (bytes([255]) * 32, bytes([255]) * 12))
    for key, nonce in patterns:
        for length in LENGTHS:
            for offset in range(4):
                for mode in ("S", "E"):
                    yield Case("boundary", mode, length, offset, key, nonce)
    for offset in range(4):
        yield Case("rfc", "E", 64, offset, RFC_KEY, RFC_NONCE, 1)
    for counter, length in ((255, 129), (65535, 129), (2**32 - 2, 128),
                            (2**32 - 1, 0), (2**32 - 1, 63), (2**32 - 1, 64)):
        for offset in range(4):
            yield Case("counter", "E", length, offset, RFC_KEY, RFC_NONCE, counter)
    for i in range(random_cases):
        key = bytes(rng.getrandbits(8) for _ in range(32))
        nonce = bytes(rng.getrandbits(8) for _ in range(12))
        length = rng.randrange(1026)
        for mode in ("S", "E"):
            yield Case("random", mode, length, i % 4, key, nonce)


def check_case(platform, case, number, openssl):
    salt = number % 256
    command = (f"XTEST {case.mode} {case.length} {case.offset} {case.counter} "
               f"{salt} {case.key.hex()} {case.nonce.hex()}")
    response = platform.send_command(command)
    if not response:
        raise TestFailure("No firmware response (timeout or target fault)")
    fields = response.split()
    if len(fields) != 7 or fields[0] != "OK":
        raise TestFailure("Invalid firmware response: " + response[:160])
    try:
        guards, inputs, state, counter, alignment = map(int, fields[1:6])
        output = b"" if fields[6] == "-" else bytes.fromhex(fields[6])
    except ValueError as error:
        raise TestFailure("Malformed firmware response") from error
    if (guards, inputs, state) != (1, 1, 1):
        raise TestFailure(f"Integrity failure: guards={guards}, inputs={inputs}, state={state}")
    if alignment != case.offset:
        raise TestFailure(f"Wrong actual output alignment: {alignment}")
    if case.mode == "E":
        expected_counter = (case.counter + (case.length + 63) // 64) % 2**32
        if counter != expected_counter:
            raise TestFailure(f"Counter is {counter}, expected {expected_counter}")
    expected = reference(case.key, case.nonce, case.length, case.counter, openssl)
    if case.group == "rfc" and output != RFC_BLOCK:
        raise TestFailure("Firmware does not match the RFC block vector")
    if output != expected:
        first = next((i for i, pair in enumerate(zip(output, expected))
                      if pair[0] != pair[1]), min(len(output), len(expected)))
        raise TestFailure(f"Keystream mismatch at byte {first}; lengths {len(output)}/{len(expected)}")


def load_qemu_platform():
    path = COURSE / "common/testing/platform_interface.py"
    spec = importlib.util.spec_from_file_location("extended_platform", path)
    if spec is None or spec.loader is None:
        raise TestFailure("Cannot load the prepared course QEMU transport")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.QEMUPlatform


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--elf", type=Path, default=ROOT / ".build/extended/chacha20_extended.elf")
    parser.add_argument("--openssl", default="openssl")
    parser.add_argument("--qemu-binary", default="qemu-system-arm")
    parser.add_argument("--qemu-port", type=int, default=5556)
    parser.add_argument("--seed", type=int, default=8439)
    parser.add_argument("--random-cases", type=int, default=100)
    parser.add_argument("--report", type=Path, default=ROOT / ".logs/extended/report.json")
    parser.add_argument("--check-reference-only", action="store_true")
    args = parser.parse_args()
    if args.random_cases < 1:
        parser.error("--random-cases must be positive; randomized tests cannot be silently disabled")
    if shutil.which(args.openssl) is None:
        parser.error("OpenSSL is required: install openssl on the host; no oracle test will be skipped")
    platform = None
    completed = 0
    group_counts = Counter()
    report = {"status": "failed", "seed": args.seed, "random_cases": args.random_cases,
              "timestamp_utc": datetime.now(timezone.utc).isoformat()}
    try:
        oracle_self_test(args.openssl)
        version = subprocess.run([args.openssl, "version"], check=True,
                                 capture_output=True, text=True, timeout=15).stdout.strip()
        report["openssl"] = version
        print("Reference:", version, flush=True)
        print("PASS: OpenSSL mapping matches the supplied RFC 8439 vector", flush=True)
        if args.check_reference_only:
            return 0
        if not args.elf.is_file() or shutil.which(args.qemu_binary) is None:
            raise TestFailure("Build the extended ELF and install QEMU before running this suite")
        source_hash = hashlib.sha256((ROOT / "src/chacha20.jazz").read_bytes()).hexdigest()
        stamp = args.elf.parent / "source.sha256"
        if not stamp.is_file() or stamp.read_text().split()[0] != source_hash:
            raise TestFailure("Firmware source stamp is missing or stale; rebuild the extended firmware")
        report["source_sha256"] = source_hash
        report["firmware_sha256"] = hashlib.sha256(args.elf.read_bytes()).hexdigest()
        revision = subprocess.run(["git", "-C", str(ROOT), "rev-parse", "HEAD"],
                                  capture_output=True, text=True)
        report["repository_commit"] = revision.stdout.strip() if revision.returncode == 0 else None
        report["course_revision"] = json.loads((ROOT / "toolchain.json").read_text())["course_revision"]
        QEMUPlatform = load_qemu_platform()
        platform = QEMUPlatform(str(args.elf.resolve()), qemu_binary=args.qemu_binary,
                                port=args.qemu_port)
        if not platform.connect():
            raise TestFailure("QEMU connection failed")
        all_cases = list(cases(args.seed, args.random_cases))
        print(f"Running {len(all_cases)} compiled-ARM cases, seed={args.seed}", flush=True)
        for number, case in enumerate(all_cases):
            try:
                check_case(platform, case, number, args.openssl)
            except Exception:
                report["failing_case"] = {**case.__dict__, "key": case.key.hex(),
                                          "nonce": case.nonce.hex(), "number": number}
                raise
            completed += 1
            group_counts[case.group] += 1
            if completed % 50 == 0:
                print(f"PASS: {completed}/{len(all_cases)} cases", flush=True)
        report["status"] = "passed"
        print(f"PASS: All {completed} extended correctness cases passed", flush=True)
        return 0
    except (OSError, ValueError, RuntimeError, subprocess.SubprocessError) as error:
        report["error"] = str(error)
        print(f"FAIL: {error}", file=sys.stderr, flush=True)
        return 1
    except KeyboardInterrupt:
        report["error"] = "Interrupted"
        print("FAIL: Interrupted", file=sys.stderr)
        return 130
    finally:
        if platform is not None:
            platform.disconnect()
        if not args.check_reference_only:
            report["completed_cases"] = completed
            report["groups"] = dict(group_counts)
            args.report.parent.mkdir(parents=True, exist_ok=True)
            args.report.write_text(json.dumps(report, indent=2) + "\n")


if __name__ == "__main__":
    sys.exit(main())
