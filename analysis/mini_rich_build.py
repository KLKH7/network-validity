"""Build the training set again, telling the model MORE about each student.

    python analysis/mini_rich_build.py DATA_FOLDER OUT_FOLDER

The first small model knew three facts about a student: gender, race and home region.
Two very different students can share all three, and then the model has no way to tell
them apart. Here the same examples are built with eight more facts, all recorded when the
student arrived, before any of the answers being predicted:

    religion, parents' income, parents' education
    five personality scores (the Big Five), each given as low, medium or high

Everything else is identical to mini_build.py: the same three questions, the same
students in train / valid / test, the same examples. So any difference in the results
comes from the fuller profile and nothing else.

"Low / medium / high" splits all students into thirds on that score. The cut points use
every student's arrival score; no later answer is involved.
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

import mini_build
from mini_build import QUESTIONS, SEED, friends_by_survey, prompt, split_students
from simulate_claude import SYSTEM

FACTS = [('yourelig_1', 'Religion at entry'), ('parentincome_1', "Parents' yearly income"),
         ('parenteduc_1', "Parents' education")]
TRAITS = [('Extraversion_1', 'Extraversion'), ('Agreeableness_1', 'Agreeableness'),
          ('Conscientiousness_1', 'Conscientiousness'), ('Neuroticism_1', 'Neuroticism'),
          ('Openness_1', 'Openness to experience')]


def describer(basic):
    """Returns a function: one student's row -> the extra profile lines for the prompt."""
    cuts = {col: basic[col].quantile([1 / 3, 2 / 3]).tolist() for col, _ in TRAITS}

    def level(col, value):
        low, high = cuts[col]
        return 'low' if value <= low else 'high' if value > high else 'medium'

    def describe(row):
        lines = [f'{label}: {row[col]}' for col, label in FACTS if pd.notna(row[col])]
        lines += [f'{label} (personality): {level(col, row[col])}' for col, label in TRAITS if pd.notna(row[col])]
        return lines

    return describe


def build(basic, friends):
    """The same records as mini_build.build, with the fuller profile in the prompt."""
    describe = describer(basic)
    records = mini_build.build(basic, friends)
    for r in records:
        _, question, options, _ = QUESTIONS[r['question']]
        row = basic.loc[r['student']]
        r['messages'][1]['content'] = prompt(row, question, options, r['survey'], r['own'], r['shown'], extra=describe(row))
    return records


def main():
    data, out = sys.argv[1], Path(sys.argv[2])
    basic = pd.read_csv(data + '/BasicSurvey.csv', low_memory=False).set_index('egoid')
    net = pd.read_csv(data + '/NetWorkSurvey.csv', low_memory=False)
    records = build(basic, friends_by_survey(net, basic.index))
    groups = split_students(sorted({r['student'] for r in records}), np.random.default_rng(SEED))
    out.mkdir(parents=True, exist_ok=True)
    for name, members in groups.items():
        rows = [r for r in records if r['student'] in members]
        np.random.default_rng(SEED).shuffle(rows)
        (out / f'{name}.jsonl').write_text('\n'.join(json.dumps({'messages': r['messages']}) for r in rows) + '\n')
        (out / f'{name}_details.jsonl').write_text('\n'.join(json.dumps(r) for r in rows) + '\n')
        print(f'{name:5s} students={len(members):4d} examples={len(rows):5d}')


if __name__ == '__main__':
    main()
