#!/usr/bin/env python3
"""Run the published "Time travel in 60 seconds" commands literally and compare outputs.

Reads the quick start from _includes/quickstart.html, so what is tested is what is
published, runs step 1 in the background as "terminal 1" and every other command with
bash in an empty directory as "terminal 2", and compares what each command prints with
the output the page shows. The image, container name and port all come from the
published step 1. Needs Docker, curl and network access to pull the pinned image (about
400 MB unpacked). The container is stopped afterwards, and the image is removed again
unless it was already present.

    python3 scripts/verify_quickstart.py
"""
import argparse
import importlib.util
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import time
from urllib.error import HTTPError, URLError
from urllib.request import urlopen

SPEC = importlib.util.spec_from_file_location('check_site', Path(__file__).resolve().with_name('check_site.py'))
checker = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(checker)

INCLUDE = Path(__file__).resolve().parents[1] / '_includes' / 'quickstart.html'


def published(include):
    steps, problem = checker.quickstart_steps(include.read_text(encoding='utf-8'))
    if problem:
        sys.exit(f'{include}: {problem}')
    if len(steps[0]) != 1 or steps[0][0][0] != 'qs-cmd':
        sys.exit(f'{include}: step 1 must be exactly one command (the server)')
    return steps


def derived(command, pattern, what):
    """Take a value the script needs to act on out of the published command itself."""
    match = re.search(pattern, command)
    if not match:
        sys.exit(f'step 1 publishes no {what}: {command!r}')
    return match.group(1)


def answering(port):
    try:
        with urlopen(f'http://127.0.0.1:{port}/', timeout=2):
            return True
    except HTTPError:
        return True  # any HTTP answer means a server is listening
    except (URLError, OSError):
        return False


def wait_for_server(server, port, timeout):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if server.poll() is not None:
            sys.exit(f'step 1 exited with status {server.returncode} before the server answered')
        if answering(port):
            return
        time.sleep(0.5)
    sys.exit(f'server did not answer within {timeout} s')


def run(command, cwd):
    started = time.monotonic()
    result = subprocess.run(['bash', '-c', command], cwd=cwd, capture_output=True, text=True, timeout=60)
    return result, round(time.monotonic() - started, 2)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--timeout', type=int, default=600, help='seconds to wait for pull and start')
    args = parser.parse_args()
    steps = published(INCLUDE)
    outputs = sum(1 for step in steps for kind, _ in step if kind == 'qs-out')
    server_command = steps[0][0][1]
    image = derived(server_command, r'(sirixdb/sirix\S*)', 'image')
    name = derived(server_command, r'--name\s+(\S+)', 'container name (--name)')
    port = derived(server_command, r'-p\s+(?:[\d.]+:)?(\d+):\d+', 'published port (-p)')
    if answering(port):
        sys.exit(f'something already answers on http://127.0.0.1:{port}/; stop it first, '
                 f'so that what is verified is the container step 1 starts')
    had_image = subprocess.run(['docker', 'image', 'inspect', image], capture_output=True).returncode == 0
    workdir = Path(tempfile.mkdtemp(prefix='sirix-quickstart-'))
    log = (workdir.parent / (workdir.name + '-terminal-1.log')).open('w')
    failures = []
    compared = 0
    print(f'empty directory: {workdir} (contents: {list(workdir.iterdir())})')
    print(f'$ {server_command}\n  (terminal 1, in the background; container {name}, port {port}; log {log.name})')
    started = time.monotonic()
    server = subprocess.Popen(['bash', '-c', server_command], cwd=workdir, stdout=log, stderr=subprocess.STDOUT)
    try:
        wait_for_server(server, port, args.timeout)
        print(f'  server answered after {round(time.monotonic() - started, 2)} s')
        for step in steps[1:]:
            for index, (kind, text) in enumerate(step):
                if kind != 'qs-cmd':
                    continue
                result, seconds = run(text, workdir)
                shown = step[index + 1][1] if index + 1 < len(step) and step[index + 1][0] == 'qs-out' else None
                actual = result.stdout.removesuffix('\n')
                print(f'$ {text}\n{actual}\n  (exit {result.returncode}, {seconds} s)')
                if result.returncode != 0:
                    failures.append(f'{text!r} exited {result.returncode}: {result.stderr.strip()}')
                elif shown is None:
                    failures.append(f'{text!r} publishes no output to compare it with')
                else:
                    compared += 1
                    if actual != shown:
                        failures.append(f'{text!r} printed {actual!r}, the page shows {shown!r}')
    finally:
        stop = subprocess.run(['docker', 'stop', name], capture_output=True, text=True)
        if stop.returncode != 0:
            failures.append(f'docker stop {name} exited {stop.returncode}: {stop.stderr.strip()}')
        try:
            server.wait(timeout=60)
        except subprocess.TimeoutExpired:
            server.kill()
            failures.append(f'step 1 was still running 60 s after docker stop {name}; '
                            f'killed the client, the container may still hold port {port}')
        log.close()
        size = subprocess.run(['docker', 'image', 'inspect', '--format', '{{.Size}}', image],
                              capture_output=True, text=True).stdout.strip()
        removal = 'kept (was present)'
        if not had_image:
            remove = subprocess.run(['docker', 'image', 'rm', image], capture_output=True, text=True)
            removal = 'removed' if remove.returncode == 0 else f'NOT removed: {remove.stderr.strip()}'
        leftovers = list(workdir.iterdir())
        shutil.rmtree(workdir)
        print(f'cleanup: docker stop {name} exited {stop.returncode}, image {removal}, '
              f'image size {size} bytes, files left in the directory: {leftovers}')
    if not compared or compared < outputs:
        failures.append(f'only {compared} of the {outputs} published outputs were compared')
    for failure in failures:
        print('FAIL', failure, file=sys.stderr)
    return 1 if failures else 0


if __name__ == '__main__':
    sys.exit(main())
