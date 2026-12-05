#!/usr/bin/env python3
"""Plot the validated batch CSV. Requires Matplotlib; never needs a board."""
import argparse
import csv
from pathlib import Path
import statistics

ROOT = Path(__file__).resolve().parent


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--input', type=Path, default=ROOT / 'analysis/batches.csv')
    parser.add_argument('--output-dir', type=Path, default=ROOT)
    args = parser.parse_args()
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    with args.input.open(newline='') as handle:
        rows = list(csv.DictReader(handle))
    lengths = [64, 128, 256, 1024]
    samples = [[float(r['cycles_per_call']) for r in rows
                if r['operation'] == 'keystream' and int(r['bytes_per_call']) == n] for n in lengths]
    if any(len(s) != 10 for s in samples):
        raise ValueError('Expected ten validated batches for every stream length')
    means = [statistics.mean(s) for s in samples]
    per_byte = [m / n for m, n in zip(means, lengths)]
    fig, axes = plt.subplots(1, 2, figsize=(10, 4.2), layout='constrained')
    x = range(4)
    for ax, values, ylabel in zip(axes, [means, per_byte], ['Cycles per call', 'Cycles per byte']):
        ax.bar(x, values, color='#245b87', width=.6)
        ax.set_xticks(list(x), [str(n) for n in lengths])
        ax.set_xlabel('Output length (bytes)')
        ax.set_ylabel(ylabel)
        ax.spines[['top', 'right']].set_visible(False)
        ax.set_axisbelow(True)
        ax.grid(axis='y', alpha=.18)
        ax.set_ylim(0, max(values) * 1.18)
        for i, value in enumerate(values):
            ax.text(i, value + max(values) * .025, f'{value:,.2f}', ha='center', fontsize=9)
    axes[0].axhline(25000, color='#9e352b', linestyle='--', linewidth=1)
    axes[0].text(0, 25400, '25,000-cycle target for 1024 B', color='#9e352b', fontsize=8)
    fig.suptitle('ChaCha20 IETF on STM32F407 · 24 MHz · aligned output', fontsize=12)
    fig.supxlabel('Mean of ten 100-call batches per length; batch ranges and SD are in analysis/summary.csv', fontsize=8)
    args.output_dir.mkdir(parents=True, exist_ok=True)
    fig.savefig(args.output_dir / 'performance.png', dpi=180)
    fig.savefig(args.output_dir / 'performance.svg', metadata={'Date': None})
    svg = args.output_dir / 'performance.svg'
    svg.write_text('\n'.join(line.rstrip() for line in svg.read_text().splitlines()) + '\n')
    plt.close(fig)


if __name__ == '__main__':
    main()
