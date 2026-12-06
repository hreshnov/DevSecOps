"""Run real localhost k6 measurements with CPU/RSS samples and isolated API processes."""
from pathlib import Path
import argparse
import csv
import hashlib
import json
import os
import platform
import shutil
import subprocess
import sys
import time
import urllib.request
import psutil

ROOT = Path(__file__).resolve().parents[1]
RUNS = {'load_baseline': ('load.js', 'async', 0),
        'stress_baseline': ('stress.js', 'async', 0),
        'stress_blocking': ('stress.js', 'blocking', 50),
        'stress_async': ('stress.js', 'async', 50)}


def stop(child):
    if child is not None and child.poll() is None:
        child.terminate()
        try:
            child.wait(timeout=10)
        except subprocess.TimeoutExpired:
            child.kill()
            child.wait()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--k6', default=shutil.which('k6'))
    parser.add_argument('--output', type=Path, default=ROOT / 'docs/evidence/performance')
    parser.add_argument('--runs', nargs='+', choices=list(RUNS), default=list(RUNS))
    args = parser.parse_args()
    if not args.k6:
        parser.error('Install k6 and add it to PATH, or provide --k6 /path/to/k6')
    if not os.getenv('ESCAPE_MASTER_CODE'):
        parser.error('Set a local fictional ESCAPE_MASTER_CODE; its value is not recorded')
    out = args.output.resolve()
    out.mkdir(parents=True, exist_ok=True)
    if any((out / (name + '.json')).exists() for name in args.runs):
        parser.error('Choose a new --output folder; existing measurements are preserved')
    descriptor_limit = None
    if os.name != 'nt':
        import resource
        _, hard = resource.getrlimit(resource.RLIMIT_NOFILE)
        target = 8192 if hard == resource.RLIM_INFINITY else min(8192, hard)
        resource.setrlimit(resource.RLIMIT_NOFILE, (target, hard))
        descriptor_limit = target
    metadata = {'platform': platform.platform(), 'python': platform.python_version(),
                'logical_cpus': os.cpu_count(), 'file_descriptor_soft_limit': descriptor_limit,
                'k6_version': subprocess.check_output([args.k6, 'version'], text=True).strip(),
                'source_sha256': {str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest()
                                  for folder in ('src', 'perf') for p in (ROOT / folder).rglob('*')
                                  if p.is_file() and p.suffix in ('.py', '.js')},
                'k6_GOMAXPROCS': 4, 'workers': 1, 'host': '127.0.0.1:8015',
                'CPU_units': '100 percent is one fully used logical CPU', 'runs': []}
    (out / 'protocol.json').write_text(json.dumps(metadata, ensure_ascii=False, indent=2))
    for name in args.runs:
        script, mode, delay = RUNS[name]
        env = {**os.environ, 'PYTHONPATH': str(ROOT / 'src'), 'AUDIT_MODE': mode,
               'AUDIT_DELAY_MS': str(delay), 'K6_NO_USAGE_REPORT': 'true', 'GOMAXPROCS': '4',
               'BASE_URL': 'http://127.0.0.1:8015', 'NO_COLOR': '1'}
        server = load = None
        print('BEGIN', name, mode, delay, flush=True)
        with (out / (name + '_server.log')).open('w') as serverlog, (out / (name + '.log')).open('w') as loadlog:
            try:
                server = subprocess.Popen([sys.executable, '-m', 'uvicorn', 'escape_lab.api:create_app',
                                           '--factory', '--host', '127.0.0.1', '--port', '8015',
                                           '--workers', '1', '--loop', 'asyncio', '--http', 'h11',
                                           '--no-access-log'], cwd=ROOT, env=env, stdout=serverlog, stderr=subprocess.STDOUT)
                for attempt in range(150):
                    if server.poll() is not None:
                        raise RuntimeError('API process exited; see server log')
                    try:
                        with urllib.request.urlopen('http://127.0.0.1:8015/health', timeout=1) as response:
                            if response.status == 200:
                                break
                    except OSError:
                        time.sleep(.1)
                else:
                    raise RuntimeError('API readiness timed out')
                started = time.monotonic()
                load = subprocess.Popen([args.k6, 'run', '--summary-mode', 'full', '--summary-export',
                                         str(out / (name + '.json')), str(ROOT / 'perf' / script)],
                                        cwd=ROOT, env=env, stdout=loadlog, stderr=subprocess.STDOUT)
                processes = {'api': psutil.Process(server.pid), 'k6': psutil.Process(load.pid)}
                for process in processes.values():
                    process.cpu_percent()
                samples = []
                while load.poll() is None:
                    if time.monotonic() - started > 200:
                        raise TimeoutError('k6 exceeded 200 seconds')
                    row = {'seconds': round(time.monotonic() - started, 3)}
                    for label, process in processes.items():
                        try:
                            row[label + '_cpu_percent'] = process.cpu_percent()
                            row[label + '_rss_MiB'] = round(process.memory_info().rss / 1048576, 2)
                            row[label + '_threads'] = process.num_threads()
                        except psutil.NoSuchProcess:
                            row[label + '_cpu_percent'] = 0
                            row[label + '_rss_MiB'] = 0
                            row[label + '_threads'] = 0
                    samples.append(row)
                    time.sleep(1)
                with (out / (name + '_resources.csv')).open('w', newline='') as stream:
                    writer = csv.DictWriter(stream, fieldnames=list(samples[0]))
                    writer.writeheader()
                    writer.writerows(samples)
                result = {'name': name, 'audit_mode': mode, 'audit_delay_ms': delay,
                          'exit': load.returncode, 'seconds': round(time.monotonic() - started, 3),
                          'max_cpu_percent': {label: max(s[label + '_cpu_percent'] for s in samples) for label in processes},
                          'max_rss_MiB': {label: max(s[label + '_rss_MiB'] for s in samples) for label in processes}}
                metadata['runs'].append(result)
                (out / 'protocol.json').write_text(json.dumps(metadata, ensure_ascii=False, indent=2))
                print('END', json.dumps(result), flush=True)
            finally:
                stop(load)
                stop(server)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
