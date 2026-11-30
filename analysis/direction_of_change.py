"""When a student changed their answer, did they move TOWARD their friends or away?

    python analysis/direction_of_change.py DATA_FOLDER ANSWERS_FOLDER results/direction.json

"Switched / kept / third answer" throws away useful information. Most questions here have
ordered options, so every answer has a position on a scale:

    Not at all (0) ... Three times a week or more (4)

Take a student whose earlier answer was at position 0 and whose friends' most common
answer is at position 3. If they now answer at position 2 they did not "switch", but they
moved most of the way toward their friends. This script sorts every case into:

    switched       landed exactly on the friends' answer
    toward         moved closer to it without landing on it
    kept           did not move
    away           moved further from it
    sideways       ended the same distance away, on the other side

and reports the average share of the gap that was closed (1 = all the way, 0 = none,
negative = moved away).

Real students: before = summer before university, after = one semester later.
Simulated students: before = the one-at-a-time answer, after = the answer in that run.
Political party is left out because its options have no order.
Only aggregate figures are written.
"""
import json
import sys
from pathlib import Path

import numpy as np

from score_controls import STEM, plurality
from score_labels import load
from simulate_claude import roster

FREQUENCY = ['Not at all', 'Less than 1-2 times a month', '1-2 times a month', '1-2 times a week', 'Three times a week or more']
MARIJUANA = ['Strongly favor', 'Favor', 'Oppose', 'Strongly oppose']
MARRIAGE = ['Strongly agree', 'Agree', 'Neither agree nor disagree', 'Disagree', 'Strongly disagree']
# question -> (column before university, column after one semester, options in order)
SCALES = {'usebeer_2': ('usebeer_1', FREQUENCY), 'usewine_2': ('usewine_1', FREQUENCY),
          'marijuana_2': ('marijuana_1', MARIJUANA), 'gaymarriage_2': (None, MARRIAGE)}
RUNS = {'list, no memory': '_label-friends', 'list, with memory': '_control-anchor',
        'history, no memory': '_enc-history', 'history, with memory': '_enc-history-anchor',
        'list, with memory, semester passed': '_enc-passage-anchor',
        'history, with memory, semester passed': '_enc-history-passage-anchor'}
SEED = 20261129


def sort_case(before, after, target):
    """Positions on the scale. Returns the category and the share of the gap closed."""
    gap, left = abs(before - target), abs(after - target)
    closed = (gap - left) / gap
    if after == target:
        return 'switched', closed
    if after == before:
        return 'kept', closed
    if left < gap:
        return 'toward', closed
    if left > gap:
        return 'away', closed
    return 'sideways', closed


def summarise(cases):
    """`cases` is a list of (before, after, target) positions with before != target."""
    names = ['switched', 'toward', 'kept', 'away', 'sideways']
    sorted_cases = [sort_case(*c) for c in cases]
    out = {'cases': len(cases)}
    for name in names:
        out[name] = round(float(np.mean([kind == name for kind, _ in sorted_cases])), 4)
    out['average_share_of_gap_closed'] = round(float(np.mean([closed for _, closed in sorted_cases])), 4)
    # A partial move is only possible when the friends' answer is at least two steps away.
    far = [sort_case(*c) for c in cases if abs(c[0] - c[2]) >= 2]
    out['when_two_or_more_steps_apart'] = {'cases': len(far), **{
        name: round(float(np.mean([kind == name for kind, _ in far])), 4) for name in names}}
    return out


def real_cases(basic, students, choose, items):
    cases = []
    for item in items:
        before_col, scale = SCALES[item]
        before, after = basic[before_col].dropna(), basic[item].dropna()
        before, after = before[before.isin(scale)], after[after.isin(scale)]
        for s in students:
            if s not in before.index or s not in after.index:
                continue
            common = plurality([before[p] for p in choose(s, before)])
            if common is None or common == before[s]:
                continue
            cases.append((scale.index(before[s]), scale.index(after[s]), scale.index(common)))
    return cases


def simulated_cases(run, alone, items):
    cases = []
    for (student, item), record in run.items():
        if item not in items:
            continue
        scale = SCALES[item][1]
        earlier, common = alone.get((student, item)), plurality(record.get('shown') or [])
        if common is None or earlier == common or not {earlier, common, record['answer']} <= set(scale):
            continue
        cases.append((scale.index(earlier), scale.index(record['answer']), scale.index(common)))
    return cases


def main():
    data, folder, out = sys.argv[1:4]
    basic, students, ties = roster(data)
    students = [int(s) for s in students]
    rng = np.random.default_rng(SEED)
    both_waves = [item for item, (before, _) in SCALES.items() if before]      # asked before and after

    def friends(s, before):
        return [f for f in ties.get(s, []) if f in before.index]

    def non_friends(s, before):
        pool = [x for x in students if x != s and x not in ties.get(s, []) and x in before.index]
        n = len(friends(s, before))
        return list(rng.choice(pool, n, replace=False)) if n else []

    result = {'questions_real_and_simulated': both_waves,
              'real': {'toward friends': summarise(real_cases(basic, students, friends, both_waves)),
                       'toward random non-friends': summarise(real_cases(basic, students, non_friends, both_waves))},
              'simulated_same_questions': {}, 'simulated_all_ordered_questions': {}}
    alone = {key: row['answer'] for key, row in load(folder, '').items()}
    for name, suffix in RUNS.items():
        if not (Path(folder) / f'{STEM}{suffix}.jsonl').exists():
            continue
        run = load(folder, suffix)
        if len(run) < len(alone):
            print(f'skipped, unfinished ({len(run)} of {len(alone)} answers):', name)
            continue
        result['simulated_same_questions'][name] = summarise(simulated_cases(run, alone, both_waves))
        result['simulated_all_ordered_questions'][name] = summarise(simulated_cases(run, alone, list(SCALES)))
    Path(out).write_text(json.dumps(result, indent=1) + '\n')
    print(json.dumps(result, indent=1))


if __name__ == '__main__':
    main()
