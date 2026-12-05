#!/usr/bin/env python3
"""Run and record both widened safety analyses; a missing proof is not a pass."""

import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys


ROOT = Path(__file__).resolve().parents[1]
ENTRIES = (
    ("crypto_stream_chacha20_ietf", "ct_len", "crypto_stream_0_1025.json"),
    ("test_chacha20_encrypt_bytes", "msg_len", "encrypt_bytes_0_1025.json"),
)
PASS_MARKER = re.compile(r"^\s*\*\*\* No Safety Violation\s*$", re.MULTILINE)


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def run_checker(command, log):
    process = subprocess.Popen(command, cwd=ROOT, stdout=subprocess.PIPE,
                               stderr=subprocess.STDOUT, text=True,
                               encoding="utf-8", errors="replace")
    lines = []
    try:
        with log.open("w") as output:
            for line in process.stdout:
                print(line, end="", flush=True)
                output.write(line)
                output.flush()
                lines.append(line)
        return process.wait(), "".join(lines)
    except BaseException:
        process.terminate()
        try:
            process.wait(timeout=10)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait()
        raise
    finally:
        if process.stdout is not None:
            process.stdout.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--jasminc", default="jasminc")
    parser.add_argument("--output-dir", type=Path,
                        default=ROOT / ".logs/security/extended-safety")
    args = parser.parse_args()
    args.output_dir.mkdir(parents=True, exist_ok=True)
    source = ROOT / "src/chacha20.jazz"
    report = {"status": "error", "timestamp_utc": datetime.now(timezone.utc).isoformat(),
              "length_range": {"min": 0, "max": 1025}, "results": []}
    try:
        source_hash = sha(source)
        report["source_sha256"] = source_hash
        report["runner_sha256"] = sha(Path(__file__))
        commit = subprocess.run(["git", "-C", str(ROOT), "rev-parse", "HEAD"],
                                capture_output=True, text=True)
        report["repository_commit"] = commit.stdout.strip() if commit.returncode == 0 else None
        compiler = shutil.which(args.jasminc)
        if compiler is None:
            raise RuntimeError("jasminc not found; enter the pinned course Nix environment")
        report["compiler_executable"] = compiler
        prepared = []
        for function, argument, filename in ENTRIES:
            config = ROOT / "verification/configs" / filename
            data = json.loads(config.read_text())
            expected = {"input_range": {argument: {"min": "0", "max": "1025"}}}
            if data != expected:
                raise RuntimeError(f"Unexpected configuration for the stated range: {config}")
            prepared.append((function, config, sha(config)))
        for function, config, config_hash in prepared:
            result = {"function": function, "configuration": config.relative_to(ROOT).as_posix(),
                      "config_sha256": config_hash, "status": "error", "returncode": None}
            report["results"].append(result)
            print(f"\nChecking {function}: public length 0–1025", flush=True)
            log = args.output_dir / (function + ".txt")
            result["log"] = log.name
            command = [compiler, "-arch=arm-m4", f"-slice={function}", "-checksafety",
                       "-safetyconfig", str(config), str(source)]
            try:
                code, text = run_checker(command, log)
                result["returncode"] = code
                if "Possible Safety Violation" in text or "Program is not safe!" in text:
                    result["status"] = "not_proved"
                elif code == 0 and PASS_MARKER.search(text):
                    result["status"] = "passed"
                else:
                    result["status"] = "error"
                print(f"Result: {function}: {result['status']} (exit {code})", flush=True)
            except OSError as error:
                result["error"] = str(error)
                print(f"Checker error: {error}", file=sys.stderr, flush=True)
            if sha(source) != source_hash or sha(config) != config_hash:
                raise RuntimeError("An analysis input changed during checking; results are invalid")
        if sha(source) != source_hash or any(sha(p) != digest for _, p, digest in prepared):
            raise RuntimeError("Analysis inputs changed; results are invalid")
        if all(r["status"] == "passed" for r in report["results"]):
            report["status"] = "passed"
            print("\nPASS: Both extended safety checks passed for lengths 0–1025", flush=True)
            return 0
        report["status"] = ("error" if any(r["status"] == "error" for r in report["results"])
                            else "not_proved")
        print("\nNOT PASSED: Wider safety coverage has not been established", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        report["status"] = "interrupted"
        print("\nInterrupted: no new passing safety claim", file=sys.stderr)
        return 130
    except (OSError, ValueError, RuntimeError, subprocess.SubprocessError) as error:
        report["status"] = "error"
        report["error"] = str(error)
        print(f"Verification stopped: {error}", file=sys.stderr)
        return 1
    finally:
        (args.output_dir / "report.json").write_text(json.dumps(report, indent=2) + "\n")
        print("Report:", args.output_dir / "report.json", flush=True)


if __name__ == "__main__":
    sys.exit(main())
