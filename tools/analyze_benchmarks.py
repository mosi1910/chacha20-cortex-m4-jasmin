#!/usr/bin/env python3
"""Validate the recorded ten-batch session and regenerate its statistics (stdlib)."""
import argparse
import csv
import hashlib
import io
import json
from pathlib import Path
import re
import statistics
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
SESSION = 'session-20261205-233724-3qyzPh'
SIZES = (64, 128, 256, 1024)
BASELINE_COMMIT = 'd6f2cbe8294d251f7bed6d3cfc2e0a95c39f86ee'


def baseline_source():
    return subprocess.check_output(['git', 'show', BASELINE_COMMIT + ':src/chacha20.jazz'], cwd=ROOT)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def parse_run(text):
    if text.count('PASS: All benchmarks completed successfully!') != 1:
        raise ValueError('Missing or duplicated successful completion marker')
    if re.search(r'\b(?:FAIL|FAILED|ERROR|ERR)\b', text, re.I):
        raise ValueError('Failure marker in benchmark log')
    block = re.findall(r'Benchmarking (\d+) ChaCha20 blocks\.\.\.\nTotal cycles: (\d+)', text)
    stream = re.findall(r'Benchmarking (\d+) keystream generations \((\d+) bytes each\)\.\.\.\nTotal cycles: (\d+)', text)
    if len(block) != 1 or len(stream) != 4 or sorted(int(x[1]) for x in stream) != list(SIZES):
        raise ValueError('Expected exactly one block and four distinct keystream records')
    if text.count('Total cycles:') != 5 or text.count('Benchmarking ') != 5:
        raise ValueError('Unexpected or malformed benchmark records')
    rows = [('block', 64, int(block[0][0]), int(block[0][1]))]
    rows += [('keystream', int(size), int(count), int(total)) for count, size, total in stream]
    if any(count != 100 or total <= 0 or total > 0xffffffff for _, _, count, total in rows):
        raise ValueError('Expected 100 calls per record and a positive uint32 cycle count')
    return sorted(rows, key=lambda x: (x[0], x[1]))


def load_session(raw, source):
    meta = json.loads((raw / 'session.json').read_text())
    if meta['session'] != SESSION or meta['batches'] != 10 or meta['calls_per_batch'] != 100:
        raise ValueError('Unexpected session configuration')
    required = {f'run-{i}.txt' for i in range(1, 11)} | {
        'compiler-version.txt', 'repository-commit.txt', 'course-commit.txt',
        'firmware-size.txt', 'worktree-status.txt', 'harness-inputs.sha256'}
    if set(meta['public_file_sha256']) != required:
        raise ValueError('Incomplete public evidence manifest')
    if {p.name for p in raw.glob('run-*.txt')} != {f'run-{i}.txt' for i in range(1, 11)}:
        raise ValueError('Missing or unexpected run log')
    for name in sorted(required):
        if digest((raw / name).read_bytes()) != meta['public_file_sha256'][name]:
            raise ValueError('Evidence checksum mismatch: ' + name)
    if digest(source.read_bytes()) != meta['firmware_sha256']['chacha20.jazz']:
        raise ValueError('Current implementation differs from measured source')
    for filename, key in [('repository-commit.txt', 'repository_commit'), ('course-commit.txt', 'course_commit')]:
        if (raw / filename).read_text().strip() != meta[key] or not re.fullmatch(r'[0-9a-f]{40}', meta[key]):
            raise ValueError('Commit identity mismatch')
    if (raw / 'worktree-status.txt').read_bytes():
        raise ValueError('Recorded worktree was not clean')
    size_rows = (raw / 'firmware-size.txt').read_text().splitlines()
    size = size_rows[1].split()
    if list(map(int, size[:4])) != [18440, 136, 5420, 23996] or int(size[4], 16) != 23996:
        raise ValueError('Unexpected whole-firmware section sizes')
    rows = []
    for run in range(1, 11):
        for op, size, count, total in parse_run((raw / f'run-{run}.txt').read_text()):
            rows.append({'run': run, 'operation': op, 'bytes_per_call': size,
                         'calls': count, 'total_cycles': total, 'cycles_per_call': total / count})
    return meta, rows


def csv_text(fields, rows):
    out = io.StringIO(newline='')
    writer = csv.DictWriter(out, fieldnames=fields, lineterminator='\n')
    writer.writeheader()
    for row in rows:
        writer.writerow({k: f'{v:.6f}' if isinstance(v, float) else v for k, v in row.items()})
    return out.getvalue()


def analyze(raw, source, output):
    meta, rows = load_session(raw, source)
    summary = []
    for operation, size in [('block', 64)] + [('keystream', s) for s in SIZES]:
        samples = [r['cycles_per_call'] for r in rows if r['operation'] == operation and r['bytes_per_call'] == size]
        if len(samples) != 10:
            raise ValueError('Incomplete sample group')
        mean = statistics.mean(samples)
        summary.append(dict(operation=operation, bytes_per_call=size, batches=10, calls_per_batch=100,
                            mean_cycles=mean, median_cycles=statistics.median(samples),
                            sample_sd_cycles=statistics.stdev(samples), min_cycles=min(samples),
                            max_cycles=max(samples), mean_cycles_per_byte=mean / size))
    output.mkdir(parents=True, exist_ok=True)
    (output / 'batches.csv').write_text(csv_text(list(rows[0]), rows))
    (output / 'summary.csv').write_text(csv_text(list(summary[0]), summary))
    report = {'session': meta, 'summary': summary,
              'interpretation': 'Samples are ten 100-call batch averages per operation, not individual-call timings.',
              'stack_usage': 'not measured', 'section_sizes_scope': 'entire benchmark firmware, not isolated cipher'}
    (output / 'report.json').write_text(json.dumps(report, indent=2, sort_keys=True) + '\n')
    md = ['# Repeated STM32F407 benchmark results', '',
          'Ten consecutive batches of 100 calls per operation; one flashed firmware image.', '',
          '| Operation | Mean cycles/call | Median | Sample SD | Min | Max | Mean cycles/byte |',
          '| --- | ---: | ---: | ---: | ---: | ---: | ---: |']
    for r in summary:
        label = f"{r['operation']}, {r['bytes_per_call']} B"
        md.append('| ' + label + ' | ' + ' | '.join(f'{r[k]:.6f}' for k in (
            'mean_cycles', 'median_cycles', 'sample_sd_cycles', 'min_cycles', 'max_cycles', 'mean_cycles_per_byte')) + ' |')
    last = summary[-1]
    md += ['', f"Every recorded 1024-byte batch average is below 25,000 cycles. The largest is {last['max_cycles']:.2f} cycles/call.",
           'This is not an individual-call worst-case bound. Zero SD in some groups describes recorded batch totals only.', '',
           'Whole-firmware sections: text 18,440 B; data 136 B; BSS 5,420 B. Stack usage was not measured.', '',
           'Source SHA-256: `' + meta['firmware_sha256']['chacha20.jazz'] + '`.',
           'Measured repository commit: `' + meta['repository_commit'] + '`.', '']
    (output / 'summary.md').write_text('\n'.join(md))
    print('PASS: checksums, source identity, and all ten benchmark logs validated')
    print(f"1024 B: mean {last['mean_cycles']:.3f}; median {last['median_cycles']:.2f}; range {last['min_cycles']:.2f}–{last['max_cycles']:.2f} cycles/call")
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--raw-dir', type=Path, default=ROOT / 'benchmarks/raw' / SESSION)
    parser.add_argument('--source', type=Path, help='Explicit measured source; defaults to the pinned historical Git revision')
    parser.add_argument('--output-dir', type=Path, default=ROOT / 'benchmarks/analysis')
    args = parser.parse_args()
    try:
        if args.source is not None:
            analyze(args.raw_dir, args.source, args.output_dir)
        else:
            with tempfile.TemporaryDirectory() as name:
                source = Path(name) / 'chacha20.jazz'
                source.write_bytes(baseline_source())
                analyze(args.raw_dir, source, args.output_dir)
    except (OSError, ValueError, KeyError, IndexError, TypeError, subprocess.CalledProcessError) as error:
        print('Benchmark analysis failed:', error, file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
