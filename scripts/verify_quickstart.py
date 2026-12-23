#!/usr/bin/env python3
"""Run the published "Time travel in 60 seconds" commands literally and compare outputs.

Reads the quick start from a built site (index.html; docs/getting-started.html must
publish the same block), runs step 1 in the background as "terminal 1" and every other
command with bash in an empty directory as "terminal 2", and compares what each command
prints with the output the page shows. Needs Docker, curl and network access to pull the
pinned image (about 400 MB unpacked). The container is stopped afterwards, and the image
is removed again unless it was already present.

    bundle exec jekyll build
    python3 scripts/verify_quickstart.py _site --record scripts/quickstart_verified.json

--record writes the commands with the outputs they actually printed; scripts/check_site.py
fails when the published quick start no longer equals that record.
"""
import argparse
from datetime import datetime, timezone
import importlib.util
import json
from pathlib import Path
import platform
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


def published(site):
    pages = {page: checker.quickstart_steps((site / page).read_text(encoding='utf-8'))
             for page in checker.QUICKSTART_PAGES}
    first = pages[checker.QUICKSTART_PAGES[0]]
    for page, steps in pages.items():
        if steps != first:
            sys.exit(f'{page} publishes a different quick start than {checker.QUICKSTART_PAGES[0]}')
    if not first or len(first[0]) != 1 or first[0][0][0] != 'qs-cmd':
        sys.exit('step 1 must be exactly one command (the server)')
    return first


def wait_for_server(server, timeout):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if server.poll() is not None:
            sys.exit(f'step 1 exited with status {server.returncode} before the server answered')
        try:
            with urlopen('http://localhost:9443/', timeout=2):
                return
        except HTTPError:
            return  # any HTTP answer means the server is listening
        except (URLError, OSError):
            time.sleep(0.5)
    sys.exit(f'server did not answer within {timeout} s')


def run(command, cwd):
    started = time.monotonic()
    result = subprocess.run(['bash', '-c', command], cwd=cwd, capture_output=True, text=True, timeout=60)
    return result, round(time.monotonic() - started, 2)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('site', type=Path, help='built site directory')
    parser.add_argument('--record', type=Path, help='write the commands and their real outputs as JSON')
    parser.add_argument('--timeout', type=int, default=600, help='seconds to wait for pull and start')
    args = parser.parse_args()
    steps = published(args.site)
    server_command = steps[0][0][1]
    image = re.search(r'sirixdb/sirix\S*', server_command).group(0)
    had_image = subprocess.run(['docker', 'image', 'inspect', image], capture_output=True).returncode == 0
    workdir = Path(tempfile.mkdtemp(prefix='sirix-quickstart-'))
    log = (workdir.parent / (workdir.name + '-terminal-1.log')).open('w')
    record = [[{'kind': 'qs-cmd', 'text': server_command}]]
    failures = []
    print(f'empty directory: {workdir} (contents: {list(workdir.iterdir())})')
    print(f'$ {server_command}\n  (terminal 1, in the background; log {log.name})')
    started = time.monotonic()
    server = subprocess.Popen(['bash', '-c', server_command], cwd=workdir, stdout=log, stderr=subprocess.STDOUT)
    try:
        wait_for_server(server, args.timeout)
        record[0][0]['seconds_until_answering'] = round(time.monotonic() - started, 2)
        print(f'  server answered after {record[0][0]["seconds_until_answering"]} s')
        for step in steps[1:]:
            recorded = []
            for index, (kind, text) in enumerate(step):
                if kind != 'qs-cmd':
                    continue
                result, seconds = run(text, workdir)
                shown = step[index + 1][1] if index + 1 < len(step) and step[index + 1][0] == 'qs-out' else None
                actual = result.stdout.removesuffix('\n')
                print(f'$ {text}\n{actual}\n  (exit {result.returncode}, {seconds} s)')
                recorded.append({'kind': 'qs-cmd', 'text': text, 'exit': result.returncode, 'seconds': seconds})
                if shown is not None:
                    recorded.append({'kind': 'qs-out', 'text': actual})
                if result.returncode != 0:
                    failures.append(f'{text!r} exited {result.returncode}: {result.stderr.strip()}')
                elif shown is not None and actual != shown:
                    failures.append(f'{text!r} printed {actual!r}, the page shows {shown!r}')
            record.append(recorded)
    finally:
        subprocess.run(['docker', 'stop', 'sirix-first-run'], capture_output=True)
        try:
            server.wait(timeout=60)
        except subprocess.TimeoutExpired:
            server.kill()
        log.close()
        size = subprocess.run(['docker', 'image', 'inspect', '--format', '{{.Size}}', image],
                              capture_output=True, text=True).stdout.strip()
        if not had_image:
            subprocess.run(['docker', 'image', 'rm', image], capture_output=True)
        leftovers = list(workdir.iterdir())
        shutil.rmtree(workdir)
        print(f'cleanup: container stopped, image {"kept (was present)" if had_image else "removed"}, '
              f'image size {size} bytes, files left in the directory: {leftovers}')
    if args.record and not failures:
        docker = subprocess.run(['docker', 'version', '--format', '{{.Server.Version}}'],
                                capture_output=True, text=True).stdout.strip()
        args.record.write_text(json.dumps({
            'verified_at': datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ'),
            'platform': f'{platform.system()} {platform.machine()}, Docker {docker}',
            'image': image,
            'steps': record,
        }, indent=2) + '\n', encoding='utf-8')
        print(f'recorded {args.record}')
    for failure in failures:
        print('FAIL', failure, file=sys.stderr)
    return 1 if failures else 0


if __name__ == '__main__':
    sys.exit(main())
