#!/usr/bin/env python3
"""Board boundary test: the extended XTEST firmware on the real STM32F4 board,
lengths 1023-1025, offsets 0-3, both entry points, all three key/nonce patterns
of tests/test_extended.py (72 cases), each compared with OpenSSL.

usage (from the repository root, after building the extended board firmware):
    python3 tests/board_boundary.py /dev/ttyUSB0 38400
"""
import hashlib, importlib.util, inspect, sys
from pathlib import Path

ROOT = Path.cwd()
def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
    return mod

ext = load('ext', ROOT / 'tests/test_extended.py')
pi = load('pi', ext.COURSE / 'common/testing/platform_interface.py')

stamp = (ROOT / '.build/extended/source.sha256').read_text().split()[0]
src = hashlib.sha256((ROOT / 'src/chacha20.jazz').read_bytes()).hexdigest()
assert stamp == src, 'firmware was not built from the current src/chacha20.jazz'
print('source sha256', src)

port, baud = sys.argv[1], int(sys.argv[2])
params = inspect.signature(pi.BoardPlatform.__init__).parameters
print('BoardPlatform', inspect.signature(pi.BoardPlatform.__init__))
kw = {}
for n in params:
    if n in ('port', 'serial_port', 'device'): kw[n] = port
    if n in ('baudrate', 'baud_rate', 'baud'): kw[n] = baud
platform = pi.BoardPlatform(**kw)
assert platform.connect(), 'board connection failed'

ext.oracle_self_test('openssl')
cases = [c for c in ext.cases(8439, 1) if c.group == 'boundary' and c.length in (1023, 1024, 1025)]
assert len(cases) == 72, len(cases)
fails = 0
try:
    for i, c in enumerate(cases):
        try:
            ext.check_case(platform, c, i, 'openssl'); r = 'PASS'
        except Exception as e:
            r = 'FAIL ' + str(e); fails += 1
        print(f'{r} mode={c.mode} length={c.length} offset={c.offset} key={c.key[:2].hex()}..', flush=True)
finally:
    platform.disconnect()
print(f'{"PASS" if not fails else "FAIL"}: {len(cases) - fails}/{len(cases)} board boundary cases passed')
sys.exit(1 if fails else 0)
