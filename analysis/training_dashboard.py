"""A local page that draws the training curves of every small-model run, live.

    python analysis/training_dashboard.py [PORT]        then open http://localhost:8765

While a model trains, mlx-lm writes one line to a log file every few steps:

      620    0.173      the error on the training examples it has just seen
      600    val 0.223  the error on held-back students (measured less often)

This script reads those log files and serves one page with two charts. The page asks for
fresh numbers every five seconds, so a run that is still training draws itself as it goes.

The x axis is "examples seen" (step x batch size), not "step". Some runs used 16 examples
a step and some used 8, so plotting against step would make them look different lengths.

Nothing leaves this machine: the page is served from localhost and only reads the logs,
which hold training numbers and no student answers.
"""
import json
import re
import sys
import time
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

DATA = Path(__file__).resolve().parent.parent / 'data'
# name shown on the page -> log file under data/
RUNS = {
    'Small model, 3 questions': 'mini/train_log_0.5b.txt',
    'Small model, 3 questions, 11 facts': 'mini_rich/train_log.txt',
    'Small model, 79 questions': 'mini_wide/train_log.txt',
    'Bigger model, 3 questions': 'mini_big/train_log.txt',
    'Bigger model, 79 questions': 'mini_big_wide/train_log.txt',
}
COLOUR_CODES = re.compile(r'\x1b\[[0-9;]*m')          # the log is coloured for a terminal
SETTINGS = re.compile(r'batch · iters\s+([\d,]+) · ([\d,]+)')
VALID = re.compile(r'^\s*(\d+)\s+val\s+([\d.]+)')
TRAIN = re.compile(r'^\s*(\d+)\s+([\d.]+)\s')


def read_run(path):
    """One log file -> its settings and the two curves, as [examples seen, error] points."""
    text = COLOUR_CODES.sub('', path.read_text(errors='ignore')).replace('\r', '\n')
    settings = SETTINGS.search(text)
    if not settings:
        return None
    batch, steps = (int(n.replace(',', '')) for n in settings.groups())
    train, valid = [], []
    for line in text.splitlines():
        if (m := VALID.match(line)):
            valid.append([int(m[1]) * batch, float(m[2])])
        elif (m := TRAIN.match(line)):
            train.append([int(m[1]) * batch, float(m[2])])
    last_step = max([p[0] for p in train + valid], default=0) // batch
    return {'batch': batch, 'steps': steps, 'last_step': last_step, 'train': train, 'valid': valid,
            'running': last_step < steps and time.time() - path.stat().st_mtime < 300}


def all_runs():
    runs = {}
    for name, log in RUNS.items():
        if (DATA / log).exists() and (run := read_run(DATA / log)):
            runs[name] = run
    return runs


class Page(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == '/data.json':
            body, kind = json.dumps(all_runs()).encode(), 'application/json'
        else:
            body, kind = (Path(__file__).parent / 'training_dashboard.html').read_bytes(), 'text/html; charset=utf-8'
        self.send_response(200)
        self.send_header('Content-Type', kind)
        self.send_header('Cache-Control', 'no-store')
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):                       # keep the terminal quiet
        pass


if __name__ == '__main__':
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8765
    print(f'Training dashboard on http://localhost:{port}', flush=True)
    HTTPServer(('127.0.0.1', port), Page).serve_forever()
