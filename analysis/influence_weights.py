"""A two-weight model of how a real student's answer changes over a semester.

    python analysis/influence_weights.py DATA_FOLDER results/influence_weights.json

Put every answer on a scale from 0 to 1 (first option = 0, last option = 1).

The whole campus moves over a semester: the average for "drank beer" goes from about 0.25
to about 0.40. So raw answers are not compared. Each answer is measured as a distance from
the campus average AT THAT TIME: +0.2 means "drinks more than the average student".

    own       how far the student was from average, the summer before university
    friends   how far their friends were from average, that same summer
    truth     how far the student is from average, one semester later

The model guesses the last from the first two:

    guess = w_own * own  +  w_friends * friends

    w_own       how much of your own position you keep
    w_friends   how much of your friends' position rubs off on you

If the two weights add up to less than 1, students drift back toward the average.

The weights are found by gradient descent, written out by hand:

    1. start with a guess for the weights
    2. measure the error: the average of (guess - truth) squared
    3. work out the slope: how the error changes if each weight is nudged up
    4. move each weight a small step downhill
    5. repeat

Half the students are used to find the weights and the other half to test them. The same
model is fitted with random non-friends in place of friends: their weight should be zero.
Only the three questions with ordered options that were asked both times are used.
Only aggregate figures are written.
"""
import json
import sys
from pathlib import Path

import numpy as np

from direction_of_change import SCALES
from simulate_claude import roster

SEED = 20261129
STEP = 0.5           # how far to move downhill each time
ROUNDS = 3000


def build_rows(basic, students, choose):
    """One row per student and question: (student, own, others' average, later answer, question).

    All three answers are on the 0-to-1 scale, not yet measured from the campus average.
    """
    rows = []
    for item, (before_col, scale) in SCALES.items():
        if before_col is None:
            continue                                         # not asked before university
        top = len(scale) - 1
        before = basic[before_col].dropna()
        after = basic[item].dropna()
        before = before[before.isin(scale)].map(scale.index) / top
        after = after[after.isin(scale)].map(scale.index) / top
        for s in students:
            others = [before[p] for p in choose(s, before)]
            if s in before.index and s in after.index and others:
                rows.append((s, before[s], float(np.mean(others)), after[s], item))
    return rows


def campus_averages(rows):
    """question -> (campus average before, campus average after)."""
    return {item: (float(np.mean([r[1] for r in rows if r[4] == item])),
                   float(np.mean([r[3] for r in rows if r[4] == item])))
            for item in sorted({r[4] for r in rows})}


def from_average(rows, campus):
    """Turn each row into distances from the campus average: own, friends, truth."""
    own = np.array([r[1] - campus[r[4]][0] for r in rows])
    friends = np.array([r[2] - campus[r[4]][0] for r in rows])
    truth = np.array([r[3] - campus[r[4]][1] for r in rows])
    return own, friends, truth


def error(w_own, w_friends, own, friends, truth):
    return float(np.mean((w_own * own + w_friends * friends - truth) ** 2))


def gradient_descent(own, friends, truth):
    w_own, w_friends = 0.5, 0.5                               # any starting point works
    for _ in range(ROUNDS):
        miss = w_own * own + w_friends * friends - truth
        # Slope of the error for each weight. Raising w_own by a little raises the guess
        # by `own`, so the squared miss changes by 2 * miss * own. Average over students.
        slope_own = np.mean(2 * miss * own)
        slope_friends = np.mean(2 * miss * friends)
        w_own -= STEP * slope_own                             # step downhill
        w_friends -= STEP * slope_friends
    return float(w_own), float(w_friends)


def exact(own, friends, truth):
    """The textbook formula for the same best weights, used to check gradient descent."""
    return [float(w) for w in np.linalg.lstsq(np.column_stack([own, friends]), truth, rcond=None)[0]]


def fit_and_test(rows, train):
    campus = campus_averages([r for r in rows if r[0] in train])   # averages from the training half only
    tr = from_average([r for r in rows if r[0] in train], campus)
    te = from_average([r for r in rows if r[0] not in train], campus)
    w_own, w_friends = gradient_descent(*tr)
    own_only = float(np.sum(tr[0] * tr[2]) / np.sum(tr[0] ** 2))   # best single weight with no friends term
    return {'rows_train': len(tr[0]), 'rows_test': len(te[0]),
            'w_own': round(w_own, 3), 'w_friends': round(w_friends, 3),
            'exact_formula_gives': [round(w, 3) for w in exact(*tr)],
            'test_error': {'this model': round(error(w_own, w_friends, *te), 5),
                           'same model without the friends term': round(error(own_only, 0, *te), 5),
                           'guess: everyone keeps their distance from average': round(error(1, 0, *te), 5),
                           'guess: everyone ends up average': round(error(0, 0, *te), 5)}}


def weight_ranges(rows, students, rng, draws=500):
    """Resample students with replacement and refit, to see how firm the weights are."""
    own, friends, truth = from_average(rows, campus_averages(rows))
    who = np.array([r[0] for r in rows])
    places = {s: np.where(who == s)[0] for s in students}
    found = []
    for _ in range(draws):
        pick = np.concatenate([places[int(s)] for s in rng.choice(students, len(students))])
        found.append(exact(own[pick], friends[pick], truth[pick]))
    low, high = np.percentile(np.array(found), [2.5, 97.5], axis=0)
    return {'all_students': {'w_own': round(exact(own, friends, truth)[0], 3), 'w_friends': round(exact(own, friends, truth)[1], 3)},
            'w_own_95': [round(float(low[0]), 3), round(float(high[0]), 3)],
            'w_friends_95': [round(float(low[1]), 3), round(float(high[1]), 3)]}


def main():
    data, out = sys.argv[1:3]
    basic, students, ties = roster(data)
    students = [int(s) for s in students]
    rng = np.random.default_rng(SEED)
    train = set(rng.permutation(students)[:len(students) // 2].tolist())

    def friends(s, before):
        return [f for f in ties.get(s, []) if f in before.index]

    def non_friends(s, before):
        pool = [x for x in students if x != s and x not in ties.get(s, []) and x in before.index]
        n = len(friends(s, before))
        return list(rng.choice(pool, n, replace=False)) if n else []

    friend_rows = build_rows(basic, students, friends)
    stranger_rows = build_rows(basic, students, non_friends)
    result = {'campus_average_before_and_after': {k: [round(a, 3), round(b, 3)] for k, (a, b) in campus_averages(friend_rows).items()},
              'friends': {**fit_and_test(friend_rows, train), **weight_ranges(friend_rows, students, rng)},
              'random_non_friends_in_place_of_friends': {**fit_and_test(stranger_rows, train),
                                                         **weight_ranges(stranger_rows, students, rng)}}
    Path(out).write_text(json.dumps(result, indent=1) + '\n')
    print(json.dumps(result, indent=1))


if __name__ == '__main__':
    main()
