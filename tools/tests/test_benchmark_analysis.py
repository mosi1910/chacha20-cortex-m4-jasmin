"""Check statistics and ensure incomplete or altered benchmark evidence fails."""
import importlib.util
import json
from pathlib import Path
import shutil
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location('analysis', ROOT / 'tools/analyze_benchmarks.py')
analysis = importlib.util.module_from_spec(spec)
spec.loader.exec_module(analysis)
RAW = ROOT / 'benchmarks/raw' / analysis.SESSION


class BenchmarkAnalysisTests(unittest.TestCase):
    def setUp(self):
        self.source_dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.source_dir.cleanup)
        self.source = Path(self.source_dir.name) / 'chacha20.jazz'
        self.source.write_bytes(analysis.baseline_source())
        self.log = (RAW / 'run-1.txt').read_text()

    def test_exact_five_records(self):
        rows = analysis.parse_run(self.log)
        self.assertEqual(len(rows), 5)
        self.assertEqual(rows[-1], ('keystream', 1024, 100, 2486052))

    def test_missing_pass_fails(self):
        with self.assertRaises(ValueError):
            analysis.parse_run(self.log.replace('PASS:', 'Incomplete:'))

    def test_failure_marker_fails(self):
        with self.assertRaises(ValueError):
            analysis.parse_run(self.log + '\nERROR: serial failure\n')

    def test_wrong_iterations_fails(self):
        with self.assertRaises(ValueError):
            analysis.parse_run(self.log.replace('Benchmarking 100 ChaCha20', 'Benchmarking 99 ChaCha20'))

    def test_duplicate_size_fails(self):
        with self.assertRaises(ValueError):
            analysis.parse_run(self.log.replace('(128 bytes each)', '(64 bytes each)'))

    def test_malformed_record_fails(self):
        with self.assertRaises(ValueError):
            analysis.parse_run(self.log.replace('Total cycles: 2486052', 'Total cycles: unavailable'))

    def test_duplicate_record_fails(self):
        with self.assertRaises(ValueError):
            analysis.parse_run(self.log + 'Benchmarking 100 ChaCha20 blocks...\nTotal cycles: 191254\n')

    def test_real_statistics(self):
        with tempfile.TemporaryDirectory() as name:
            report = analysis.analyze(RAW, self.source, Path(name))
            last = report['summary'][-1]
            self.assertAlmostEqual(last['mean_cycles'], 24860.598)
            self.assertAlmostEqual(last['sample_sd_cycles'], .16450599448693168)
            self.assertEqual(last['max_cycles'], 24860.92)
            rows = (Path(name) / 'batches.csv').read_text().splitlines()
            self.assertEqual(len(rows), 51)
            self.assertEqual(json.loads((Path(name) / 'report.json').read_text())['stack_usage'], 'not measured')

    def test_changed_log_rejected(self):
        with tempfile.TemporaryDirectory() as name:
            copy = Path(name) / 'raw'
            shutil.copytree(RAW, copy)
            (copy / 'run-1.txt').write_text(self.log + '\n')
            with self.assertRaisesRegex(ValueError, 'checksum mismatch'):
                analysis.load_session(copy, self.source)

    def test_changed_source_rejected(self):
        with tempfile.TemporaryDirectory() as name:
            source = Path(name) / 'changed.jazz'
            source.write_text('// changed source\n')
            with self.assertRaisesRegex(ValueError, 'differs from measured source'):
                analysis.load_session(RAW, source)

    def test_unexpected_run_rejected(self):
        with tempfile.TemporaryDirectory() as name:
            copy = Path(name) / 'raw'
            shutil.copytree(RAW, copy)
            (copy / 'run-11.txt').write_text(self.log)
            with self.assertRaisesRegex(ValueError, 'unexpected run'):
                analysis.load_session(copy, self.source)


if __name__ == '__main__':
    unittest.main()
