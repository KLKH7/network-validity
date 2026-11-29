"""Score the label runs: same answers shown, different words for who gave them.

    python analysis/score_labels.py DATA_FOLDER ANSWERS_FOLDER results/labels.json

For each label we take the cases where a student's one-at-a-time answer differed from
the most common answer they were shown, and ask what they did next:

    switched   gave the most common answer shown
    kept       repeated their own earlier answer
    other      gave some third answer

If the model gives the relationship any weight, "switched" should rise from
disliked -> students -> friends -> close. Only aggregate figures are written.

The script also reports the human side of the same question: in the real survey,
do friends rated "especially close" agree more often than less close friends?
"""
import collections
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from score_controls import STEM, any_two, plurality
from simulate_claude import ITEMS, LABELS, roster

ORDER = ['disliked', 'students', 'friends', 'close']       # weakest tie to strongest
CLOSENESS = {'Distant': 0, 'LessThanClose': 1, 'MerelyClose': 2, 'EspeciallyClose': 3}


def load(folder, suffix):
    path = Path(folder) / f'{STEM}{suffix}.jsonl'
    rows = [json.loads(line) for line in path.read_text().splitlines()]
    return {(r['egoid'], r['item']): r for r in rows if r['answer']}


def interval(flags, draws=2000, seed=1):
    """Middle 95% of the share when the cases are resampled with replacement."""
    flags = np.asarray(flags, dtype=float)
    rng = np.random.default_rng(seed)
    means = rng.choice(flags, (draws, flags.size)).mean(axis=1)
    return [round(float(x), 4) for x in np.percentile(means, [2.5, 97.5])]


def score_label(run, alone, students, pairs):
    switched, kept = [], []
    for (student, item), record in run.items():
        earlier, shown = alone.get((student, item)), plurality(record.get('shown') or [])
        if earlier is None or shown is None or earlier == shown:
            continue
        switched.append(record['answer'] == shown)
        kept.append(record['answer'] == earlier)
    answer = {key: record['answer'] for key, record in run.items()}
    everyone, friends = [], []
    for item in ITEMS:
        everyone.append(any_two([answer[(s, item)] for s in students if (s, item) in answer]))
        both = [(a, b) for a, b in pairs if (a, item) in answer and (b, item) in answer]
        friends.append(np.mean([answer[(a, item)] == answer[(b, item)] for a, b in both]))
    return {'cases_where_earlier_differed': len(switched),
            'switched': round(float(np.mean(switched)), 4), 'switched_95': interval(switched),
            'kept': round(float(np.mean(kept)), 4),
            'other': round(float(1 - np.mean(switched) - np.mean(kept)), 4),
            'any_two_agree': round(float(np.mean(everyone)), 4),
            'friend_pairs_agree': round(float(np.mean(friends)), 4)}


def real_by_closeness(data, basic):
    """Real students: agreement for especially close friends, other friends, and any two students."""
    net = pd.read_csv(data + '/NetWorkSurvey.csv', low_memory=False)
    ties = net[(net.wave == 'Wave2') & net.alterid.isin(basic.index) & (net.friend == True) & (net.egoid != net.alterid)]
    closest = {}
    for a, b, c in ties[['egoid', 'alterid', 'close']].itertuples(index=False):
        pair = (min(a, b), max(a, b))
        closest[pair] = max(closest.get(pair, -1), CLOSENESS.get(c, -1))
    groups = {'especially_close': [p for p, c in closest.items() if c == 3],
              'other_friends': [p for p, c in closest.items() if 0 <= c <= 2]}
    out = {name: [] for name in groups}
    out['any_two_students'] = []
    for item in ITEMS:
        col = basic[item].dropna()
        out['any_two_students'].append(any_two(col.tolist()))
        for name, pairs in groups.items():
            out[name].append(np.mean([col[a] == col[b] for a, b in pairs if a in col.index and b in col.index]))
    result = {name: round(float(np.mean(v)), 4) for name, v in out.items()}
    result['pairs'] = {name: len(pairs) for name, pairs in groups.items()}
    return result


def main():
    data, folder, out = sys.argv[1:4]
    basic, students, ties = roster(data)
    students = [int(s) for s in students]
    pairs = sorted({(min(a, b), max(a, b)) for a in ties for b in ties[a]})
    alone = {key: row['answer'] for key, row in load(folder, '').items()}
    result = {'model': 'claude-haiku-5-5', 'labels': {}, 'wording': {name: LABELS[name][1] for name in ORDER},
              'real_students': real_by_closeness(data, basic)}
    for name in ORDER:
        result['labels'][name] = score_label(load(folder, f'_label-{name}'), alone, students, pairs)
    Path(out).write_text(json.dumps(result, indent=1) + '\n')
    print(json.dumps(result, indent=1))


if __name__ == '__main__':
    main()
