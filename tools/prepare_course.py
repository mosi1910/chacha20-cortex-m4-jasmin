#!/usr/bin/env python3
"""Prepare the pinned, ignored course checkout without changing project source."""

import argparse
import ast
import hashlib
import json
from pathlib import Path
import subprocess
import sys


ROOT = Path(__file__).resolve().parents[1]
COURSE = ROOT / ".course" / "ecsw-assignments-public"
LOCK = json.loads((ROOT / "toolchain.json").read_text())
ASSIGNMENT = Path("assignment1-chacha20")
MANAGED = (
    ASSIGNMENT / "src/main.c",
    ASSIGNMENT / "tests/test_chacha20.py",
    ASSIGNMENT / "tests/test_bench-chacha20.py",
)


def run(*args, capture=False):
    return subprocess.run(
        args, check=True, stdout=subprocess.PIPE if capture else None
    ).stdout


def git(*args):
    return run("git", "-C", str(COURSE), *args, capture=True)


def replace_once(text, before, after):
    if text.count(before) != 1:
        raise ValueError(f"Unexpected upstream text: {before!r}")
    return text.replace(before, after, 1)


def fix_runner(text, benchmark=False):
    """Keep test logic, returning nonzero for early exits or failed assertions."""
    head, marker, body = text.partition("def main():\n")
    expected_returns = 2 if benchmark else 3
    footer = '    finally:\n        uart.disconnect()\n\n\nif __name__ == "__main__":\n    main()\n'
    error = (
        '    except AssertionError as e:\n        print(f"\\nFAIL: Benchmark failed: {e}")\n'
        if benchmark else
        '    except AssertionError as e:\n        print(f"\\nFAIL: Test suite failed: {e}")\n'
    )
    if not marker or body.count("        return\n") != expected_returns:
        raise ValueError("Unexpected upstream runner entry point")
    body = body.replace("        return\n", "        return 1\n")
    body = replace_once(body, error, error + "        return 1\n")
    body = replace_once(
        body, footer,
        '    finally:\n        uart.disconnect()\n\n    return 0\n\n\nif __name__ == "__main__":\n    sys.exit(main())\n',
    )
    result = head + marker + body
    ast.parse(result)
    return result


def extend_benchmark(firmware, host):
    start = firmware.index("static void handle_benchmark_keystream(")
    end = firmware.index("\n}", start) + 2
    handler = firmware[start:end]
    for before, after in (
        ("length > 256", "length > 1024"),
        ("max 256", "max 1024"),
        ("keystream[256]", "keystream[1024]"),
    ):
        handler = replace_once(handler, before, after)
    firmware = firmware[:start] + handler + firmware[end:]
    anchor = "        bench_chacha20_keystream(uart, num_tests=100, length=256)  # 4 blocks"
    host = replace_once(
        host, anchor,
        anchor + "\n        bench_chacha20_keystream(uart, num_tests=100, length=1024)  # 16 blocks",
    )
    return firmware, host


def write_changed(path, data):
    if not path.exists() or path.read_bytes() != data:
        path.write_bytes(data)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mode", choices=("validation", "benchmark", "original"),
                        default="validation")
    args = parser.parse_args()
    revision = LOCK["course_revision"]

    if not COURSE.exists():
        COURSE.parent.mkdir(parents=True, exist_ok=True)
        run("git", "clone", "--no-checkout", LOCK["course_repository"], str(COURSE))
        git("checkout", "--detach", revision)
    if not (COURSE / ".git").exists():
        raise ValueError(f"Expected a dedicated Git checkout at {COURSE}")
    if git("rev-parse", "HEAD").decode().strip() != revision:
        raise ValueError("Dependency revision differs from toolchain.json; no files replaced")
    git("submodule", "update", "--init", "--recursive")

    # Read only committed originals, so switching modes is repeatable.
    originals = {}
    for relative in MANAGED:
        data = git("show", f"{revision}:{relative.as_posix()}")
        expected = LOCK["upstream_file_sha256"][relative.as_posix()]
        if hashlib.sha256(data).hexdigest() != expected:
            raise ValueError(f"Upstream content hash differs: {relative}")
        originals[relative] = data.decode()

    firmware, tests, bench = (originals[path] for path in MANAGED)
    if args.mode != "original":
        tests = fix_runner(tests)
    if args.mode == "benchmark":
        firmware, bench = extend_benchmark(firmware, bench)
        bench = fix_runner(bench, benchmark=True)

    for relative, text in zip(MANAGED, (firmware, tests, bench)):
        write_changed(COURSE / relative, text.encode())
    source = (ROOT / "src/chacha20.jazz").read_bytes()
    write_changed(COURSE / ASSIGNMENT / "src/chacha20.jazz", source)
    print(f"Prepared {args.mode} harness at {COURSE}")
    print(f"Implementation SHA-256: {hashlib.sha256(source).hexdigest()}")
    print("Only the generated dependency checkout was updated.")


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        print(f"Preparation failed: {error}", file=sys.stderr)
        sys.exit(1)
