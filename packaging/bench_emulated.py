"""Count QEMU guest instructions in a marked ChaCha20 call window."""
import hashlib
import importlib.util
import json
from pathlib import Path
import re
import resource
import subprocess
import sys
import tempfile

ROOT = Path("/opt/project")
PACKAGE = Path("/opt/package")
COURSE = ROOT / ".course/ecsw-assignments-public"
SIZES = (64, 128, 256, 1024)
POINTS = [(n, a) for n in SIZES for a in (0, 1)]
TRACE = re.compile(rb"^Trace 0: [^\[]+\[[0-9a-fA-F]+/([0-9a-fA-F]+)/")


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def command(*args):
    return subprocess.check_output(args, text=True).strip()


def require(ok, message):
    if not ok:
        raise RuntimeError(message)


def make_harness(harness):
    original = ROOT / "tests/firmware"
    (harness / "Makefile").write_bytes((original / "Makefile").read_bytes())
    c = (original / "main.c").read_text()
    anchor = "        crypto_stream_chacha20_ietf(out, nonce, key, length);"
    require(c.count(anchor) == 1, "Unexpected stream call in test firmware")
    require(c.count("\nint main(void) {") == 1, "Unexpected firmware entry point")
    c = c.split("\nint main(void) {", 1)[0].replace(
        anchor, "        measured(out, nonce, key, length);"
    )
    declaration = "static void handle_command(const char *text) {"
    require(c.count(declaration) == 1, "Unexpected command handler")
    wrapper = r'''
static __attribute__((noipa)) void measured(
    uint8_t *out, uint8_t *nonce, uint8_t *key, uint32_t length) {
    __asm__ volatile(".global bench_begin\nbench_begin:\nnop" ::: "memory");
    crypto_stream_chacha20_ietf(out, nonce, key, length);
    __asm__ volatile(".global bench_end\nbench_end:\nnop" ::: "memory");
}
'''
    c = c.replace(declaration, wrapper + "\n" + declaration)
    requests = [
        f"XTEST S {n} {a} 0 {i} {bytes(range(32)).hex()} 000000090000004a00000000"
        for i, (n, a) in enumerate(POINTS)
    ]
    c += '\nint main(void) {\n    __asm__ volatile("cpsid i" ::: "memory");\n'
    c += "".join(f"    handle_command({json.dumps(x)});\n" for x in requests)
    c += r'''
    static const uint32_t exit_args[2] = {0x20026u, 0u};
    register uint32_t operation __asm__("r0") = 0x20u;
    register const uint32_t *args __asm__("r1") = exit_args;
    __asm__ volatile("bkpt 0xab" : "+r"(operation) : "r"(args) : "memory");
    for (;;) {}
}
'''
    (harness / "main.c").write_text(c)
    return sha(harness / "main.c")


def read_counts(trace, start, end, entry):
    rows = []
    active = False
    count = hits = 0
    with trace.open("rb") as stream:
        for line in stream:
            match = TRACE.match(line)
            if not match:
                continue
            pc = int(match[1], 16)
            if pc == start:
                require(not active, "Repeated start marker")
                active, count, hits = True, 0, 0
            elif pc == end:
                require(active and count > 0 and hits == 1, "Invalid call window")
                rows.append(count)
                active = False
            elif active:
                count += 1
                hits += pc == entry
    require(not active and len(rows) == len(POINTS), "Missing QEMU trace windows")
    return rows


def trace_limit():
    cap = 128 * 1024 * 1024
    resource.setrlimit(resource.RLIMIT_FSIZE, (cap, cap))


def run_once(elf, trace, oracle):
    symbols = {}
    wanted = {"bench_begin", "bench_end", "crypto_stream_chacha20_ietf"}
    for line in command("arm-none-eabi-nm", str(elf)).splitlines():
        p = line.split()
        if len(p) == 3 and p[-1] in wanted:
            symbols[p[-1]] = int(p[0], 16) & ~1
    require(symbols.keys() == wanted, "Missing ELF symbols")
    run = subprocess.run(
        ["qemu-system-arm", "-M", "mps2-an386", "-display", "none",
         "-monitor", "none", "-serial", "stdio", "-semihosting",
         "-accel", "tcg,thread=single,one-insn-per-tb=on",
         "-d", "exec,nochain", "-D", str(trace), "-kernel", str(elf)],
        stdin=subprocess.DEVNULL, capture_output=True, text=True,
        timeout=180, preexec_fn=trace_limit,
    )
    require(run.returncode == 0, f"QEMU exit {run.returncode}: {run.stderr[-2000:]}")
    responses = [s for s in run.stdout.splitlines() if s.startswith(("OK ", "ERR "))]
    require(len(responses) == len(POINTS), "Wrong number of firmware responses")

    class Transport:
        def send_command(self, _):
            return next(replies)

    replies = iter(responses)
    for i, (length, offset) in enumerate(POINTS):
        case = oracle.Case("benchmark", "S", length, offset,
                           oracle.RFC_KEY, oracle.RFC_NONCE)
        oracle.check_case(Transport(), case, i, "openssl")

    counts = read_counts(trace, symbols["bench_begin"], symbols["bench_end"],
                         symbols["crypto_stream_chacha20_ietf"])
    trace.unlink()
    return counts


def main():
    report_path = Path(sys.argv[1])
    spec = importlib.util.spec_from_file_location("oracle", ROOT / "tests/test_extended.py")
    oracle = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = oracle
    spec.loader.exec_module(oracle)
    oracle.oracle_self_test("openssl")
    report = {
        "metric": "qemu_guest_instructions_in_call_window",
        "scope": "crypto_stream_chacha20_ietf and its callees, including caller instructions between markers",
        "hardware_cycles": None,
        "machine": "mps2-an386",
        "repetitions": 2,
        "toolchain": json.loads((ROOT / "toolchain.json").read_text()),
        "qemu": command("qemu-system-arm", "--version").splitlines()[0],
        "arm_gcc": command("arm-none-eabi-gcc", "--version").splitlines()[0],
        "openssl": command("openssl", "version"),
        "versions": json.loads((PACKAGE / "revisions.json").read_text()),
        "runs": {},
    }
    with tempfile.TemporaryDirectory(prefix="chacha20-trace-") as tmp:
        base = Path(tmp)
        harness = base / "harness"
        harness.mkdir()
        report["measurement_harness_sha256"] = make_harness(harness)
        for tag, source_root in (("v1.0.0", Path("/opt/baseline")), ("v1.1.0", ROOT)):
            build = base / tag
            subprocess.run(
                ["make", "-C", str(harness), "all", "PLATFORM=qemu",
                 f"PROJECT_ROOT={source_root}", f"REPO_ROOT={COURSE}",
                 f"BUILD_DIR={build}"], check=True,
            )
            elf = build / "chacha20_extended.elf"
            source_hash = sha(source_root / "src/chacha20.jazz")
            require((build / "source.sha256").read_text().split()[0] == source_hash,
                    "Stale or mismatched firmware")
            first = run_once(elf, base / "qemu.trace", oracle)
            second = run_once(elf, base / "qemu.trace", oracle)
            require(first == second, f"Instruction counts differed for {tag}")
            report["runs"][tag] = {
                "firmware_sha256": sha(elf), "source_sha256": source_hash,
                "instruction_counts": first,
            }

    before = report["runs"]["v1.0.0"]["instruction_counts"]
    after = report["runs"]["v1.1.0"]["instruction_counts"]
    report["comparison"] = [
        {"bytes": n, "output_offset_mod_4": a, "v1.0.0": b, "v1.1.0": c,
         "delta_instructions": c - b}
        for (n, a), b, c in zip(POINTS, before, after)
    ]
    for row in report["comparison"]:
        print(f'{row["bytes"]:4} B offset={row["output_offset_mod_4"]}: '
              f'{row["v1.0.0"]} -> {row["v1.1.0"]} guest instructions')
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(json.dumps(report, indent=2) + "\n")
    print(f"PASS: reference checks and repeatable instruction counts: {report_path}")


if __name__ == "__main__":
    main()
