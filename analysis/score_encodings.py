"""Score the two-by-two grid: how friends are presented, and whether the student has a memory.

    python analysis/score_encodings.py DATA_FOLDER ANSWERS_FOLDER results/encodings.json

                         no memory            reminded of own earlier answer
    friends as a list    _label-friends       _control-anchor
    friends as history   _enc-history         _enc-history-anchor

Every cell shows the same friends' answers and starts from the same one-at-a-time run.
For each cell we take the cases where the student's earlier answer differed from the most
common answer shown and ask what they did: switched, kept, or gave a third answer.

The real figures from real_switching.py are copied in beside them as the target.
A cell whose answer file is missing or unfinished is skipped. Only aggregate figures are written.
"""
import json
import sys
from pathlib import Path

from score_controls import STEM
from score_labels import load, score_label
from simulate_claude import roster

CELLS = {'list, no memory': '_label-friends', 'list, with memory': '_control-anchor',
         'history, no memory': '_enc-history', 'history, with memory': '_enc-history-anchor',
         # the two memory cells again, also told that a semester has passed
         'list, with memory, semester passed': '_enc-passage-anchor',
         'history, with memory, semester passed': '_enc-history-passage-anchor'}


def main():
    data, folder, out = sys.argv[1:4]
    basic, students, ties = roster(data)
    students = [int(s) for s in students]
    pairs = sorted({(min(a, b), max(a, b)) for a in ties for b in ties[a]})
    alone = {key: row['answer'] for key, row in load(folder, '').items()}
    result = {'model': 'claude-haiku-5-5', 'cells': {}}
    for name, suffix in CELLS.items():
        if not (Path(folder) / f'{STEM}{suffix}.jsonl').exists():
            print('skipped, no file yet:', name)
            continue
        run = load(folder, suffix)
        if len(run) < len(alone):
            print(f'skipped, unfinished ({len(run)} of {len(alone)} answers):', name)
            continue
        result['cells'][name] = score_label(run, alone, students, pairs)
    real = Path(out).parent / 'real_switching.json'
    if real.exists():
        result['real_students_one_semester'] = json.loads(real.read_text())['groups']['friends']
    Path(out).write_text(json.dumps(result, indent=1) + '\n')
    print(json.dumps(result, indent=1))


if __name__ == '__main__':
    main()
