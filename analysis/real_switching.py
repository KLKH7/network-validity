"""How often did REAL students move to their friends' most common answer?

    python analysis/real_switching.py DATA_FOLDER results/real_switching.json

The label and control runs ask: when a simulated student's answer differs from the most
common answer shown, how often do they switch to it? This script asks the nearest
question the real survey can answer.

    before   the survey taken the summer before university (wave 1)
    after    the survey taken after one semester (wave 2)
    friends  the students each person named as friends in wave 2

For each student and question, take the most common BEFORE answer among their friends.
If the student's own BEFORE answer was different, look at their AFTER answer:

    switched   it now equals the friends' most common answer
    kept       it still equals their own earlier answer
    other      it is some third answer

Random non-friends are the comparison: people drift toward popular answers anyway, so
only the gap between friends and non-friends can be put down to friendship.

Same-sex marriage is left out because it was not asked before university.
Only aggregate figures are written.
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from score_controls import plurality
from score_labels import CLOSENESS, interval
from simulate_claude import roster

ITEMS = {'Drank beer': ('usebeer_1', 'usebeer_2'), 'Drank wine or liquor': ('usewine_1', 'usewine_2'),
         'Political party': ('polparty_1_1', 'polparty_1_2'), 'Legalising marijuana': ('marijuana_1', 'marijuana_2')}
SEED = 20261129


def closeness_of_pairs(data, basic):
    """(smaller id, larger id) -> highest closeness rating either student gave, 0 to 3."""
    net = pd.read_csv(data + '/NetWorkSurvey.csv', low_memory=False)
    rows = net[(net.wave == 'Wave2') & net.alterid.isin(basic.index) & (net.friend == True) & (net.egoid != net.alterid)]
    closest = {}
    for a, b, c in rows[['egoid', 'alterid', 'close']].itertuples(index=False):
        pair = (min(a, b), max(a, b))
        closest[pair] = max(closest.get(pair, -1), CLOSENESS.get(c, -1))
    return closest


def tally(basic, students, choose):
    """`choose(student, before)` returns the people whose BEFORE answers count as 'shown'."""
    switched, kept = [], []
    for name, (b, a) in ITEMS.items():
        before, after = basic[b].dropna(), basic[a].dropna()
        if name == 'Legalising marijuana':
            after = after[after != 'Not sure']      # the first survey had no "Not sure" option
        for s in students:
            if s not in before.index or s not in after.index:
                continue
            common = plurality([before[p] for p in choose(s, before)])
            if common is None or common == before[s]:
                continue                            # nothing to switch to
            switched.append(after[s] == common)
            kept.append(after[s] == before[s])
    return {'cases': len(switched),
            'switched': round(float(np.mean(switched)), 4), 'switched_95': interval(switched),
            'kept': round(float(np.mean(kept)), 4),
            'other': round(float(1 - np.mean(switched) - np.mean(kept)), 4)}


def main():
    data, out = sys.argv[1:3]
    basic, students, ties = roster(data)
    students = [int(s) for s in students]
    closest = closeness_of_pairs(data, basic)
    rng = np.random.default_rng(SEED)

    def friends(s, before):
        return [f for f in ties.get(s, []) if f in before.index]

    def close_friends(s, before):
        return [f for f in friends(s, before) if closest[(min(s, f), max(s, f))] == 3]

    def other_friends(s, before):
        return [f for f in friends(s, before) if closest[(min(s, f), max(s, f))] < 3]

    def non_friends(s, before):
        """As many random non-friends as the student has friends."""
        pool = [x for x in students if x != s and x not in ties.get(s, []) and x in before.index]
        n = len(friends(s, before))
        return list(rng.choice(pool, n, replace=False)) if n else []

    groups = {'friends': friends, 'especially_close_friends': close_friends,
              'other_friends': other_friends, 'random_non_friends': non_friends}
    result = {'questions': list(ITEMS), 'groups': {name: tally(basic, students, f) for name, f in groups.items()}}
    Path(out).write_text(json.dumps(result, indent=1) + '\n')
    print(json.dumps(result, indent=1))


if __name__ == '__main__':
    main()
