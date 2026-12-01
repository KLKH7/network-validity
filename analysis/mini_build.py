"""Build the training set for a small model trained on what real students did.

    python analysis/mini_build.py DATA_FOLDER OUT_FOLDER

NetHealth surveyed the same students up to eight times. Every pair of consecutive surveys
gives one example per student and question:

    what the model is shown   profile, the student's answer last time,
                              and what their friends answered last time
    what it must produce      the answer the student actually gave this time

So the model is never told how people behave. It has to learn it from thousands of real
before-and-after pairs. That is the difference from every prompted run in this project.

Students are split into three groups, and a student is only ever in one of them:

    train   the model learns from these
    valid   used during training to see whether it is learning or just memorising
    test    never seen in training; all the results come from these

Three questions are used because they were asked in most surveys: beer, wine or liquor,
and political party. The files written here hold student-level answers, so OUT_FOLDER
must stay out of the repository (anything under data/ is ignored by git).
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from simulate_claude import FREQUENCY, PROFILE, SYSTEM

ACTIVITY = 'How often did you do this during the last semester?'
PARTY = ['Republican', 'Democrat', 'Independent', 'Other', 'No preference']
# name -> (column stem, question, options, surveys in which it was asked)
QUESTIONS = {
    'beer': ('usebeer_', ACTIVITY + ' Drank beer', FREQUENCY, range(1, 9)),
    'wine': ('usewine_', ACTIVITY + ' Drank wine or liquor', FREQUENCY, range(1, 9)),
    'party': ('polparty_1_', 'Generally speaking, do you usually think of yourself as a Republican, a Democrat, an Independent, or what?',
              PARTY, range(1, 7)),
}
SEED = 20261130
SHARES = {'train': 0.7, 'valid': 0.1, 'test': 0.2}


def friends_by_survey(net, known):
    """survey number -> student -> the students they named as friends in that survey."""
    rows = net[(net.friend == True) & net.alterid.isin(known) & (net.egoid != net.alterid)]
    out = {}
    for wave, ego, alter in rows[['wave', 'egoid', 'alterid']].itertuples(index=False):
        out.setdefault(int(wave[-1]), {}).setdefault(int(ego), set()).add(int(alter))
    return out


def prompt(row, question, options, survey, own, friend_answers, extra=()):
    """`extra` is a list of further 'label: value' lines about the student (see mini_rich_build.py)."""
    lines = ['You are answering a survey as one specific university student.', '']
    lines += [f'{label}: {row[col]}' for col, label in PROFILE if pd.notna(row[col])]
    lines += list(extra)
    lines += [f'Survey round: {survey} of 8', '', f'Question: {question}', 'Options:']
    lines += [f'- {o}' for o in options]
    lines += ['', f'In the previous survey this student answered: {own}']
    if friend_answers:
        lines.append('In the previous survey their friends answered: ' + '; '.join(friend_answers))
    lines += ['', 'Reply with exactly one option.']
    return '\n'.join(lines)


def build(basic, friends):
    """One record per student, question and pair of consecutive surveys."""
    records = []
    for name, (stem, question, options, surveys) in QUESTIONS.items():
        for now in list(surveys)[1:]:
            before, after = basic[f'{stem}{now - 1}'], basic[f'{stem}{now}']
            for s in basic.index[before.isin(options) & after.isin(options)]:
                named = sorted(friends.get(now, {}).get(int(s), ()))
                shown = [before[f] for f in named if before.get(f) in options]
                records.append({'student': int(s), 'question': name, 'survey': now,
                                'own': before[s], 'shown': shown, 'answer': after[s],
                                'messages': [{'role': 'system', 'content': SYSTEM},
                                             {'role': 'user', 'content': prompt(basic.loc[s], question, options, now, before[s], shown)},
                                             {'role': 'assistant', 'content': after[s]}]})
    return records


def split_students(students, rng):
    order = rng.permutation(students)
    a = int(SHARES['train'] * len(order))
    b = a + int(SHARES['valid'] * len(order))
    return {'train': set(order[:a].tolist()), 'valid': set(order[a:b].tolist()), 'test': set(order[b:].tolist())}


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
        with_friends = sum(bool(r['shown']) for r in rows)
        changed = np.mean([r['own'] != r['answer'] for r in rows])
        print(f'{name:5s} students={len(members):4d} examples={len(rows):5d} with friends shown={with_friends:5d} changed their answer={changed:.0%}')


if __name__ == '__main__':
    main()
