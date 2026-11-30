"""Build a WIDER training set: about eighty questions instead of three.

    python analysis/mini_wide_build.py DATA_FOLDER OLD_MINI_FOLDER OUT_FOLDER

The first small model was trained on three questions and failed on questions it had never
seen. The idea tested here: a model shown many different questions has to learn "how
students answer and change", because no single question can be memorised.

Questions used for training (each asked in several surveys):

    activities    14 "how often did you..." items (beer, exercise, volunteering, politics...)
    party, naps   one question each
    personality   the 44 statements of the Big Five Inventory
    self-esteem   the 10 statements of the Rosenberg scale
    stress        9 items of the Perceived Stress Scale

Four questions are kept OUT of training completely, for testing (see mini_transfer.py):
caffeine, tobacco, legalising marijuana, and general health.

The data file gives only column names (BigFive_7_2), not the wording. The wording below is
the standard published wording of each scale; the item numbering was checked against the
data (statements that should disagree with each other do). The activity wording is ours.

Every question gives at most PER_QUESTION training examples, so that the 44 personality
statements do not drown out everything else. Students stay in the same train / valid /
test groups as in the first model, so the test students are still never seen.
The files hold student-level answers, so OUT_FOLDER must stay under data/.
"""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from mini_build import ACTIVITY, PARTY, friends_by_survey, prompt
from simulate_claude import FREQUENCY, SYSTEM

SEED = 20261130
PER_QUESTION = {'train': 150, 'valid': 12}

AGREE = ['Strongly Disagree', 'Disagree', 'Neither Agree nor Disagree', 'Agree', 'Strongly Agree']
OFTEN = ['Never', 'Almost Never', 'Sometimes', 'Fairly Often', 'Very Often']
NAPS = ['Never', 'Once per week', '2-3 times per week', '4-5 times per week', 'Every day or almost every day']
# The same option was spelled differently in different surveys.
SAME_OPTION = {'Neutral': 'Neither Agree nor Disagree', 'Strongly agree': 'Strongly Agree'}

ACTIVITIES = {
    'usebeer_': 'Drank beer', 'usewine_': 'Drank wine or liquor', 'usedrugs_': 'Used recreational drugs',
    'clubsports_': 'Played club or intramural sports', 'swimming_': 'Went swimming',
    'exercisealone_': 'Exercised alone', 'exerciseothers_': 'Exercised with other people',
    'socotherrace_': 'Socialized with someone of another racial or ethnic group',
    'discussrelig_': 'Discussed religion', 'discusspol_': 'Discussed politics',
    'commcause_': 'Worked on a community cause', 'volunteer_': 'Did volunteer work',
    'attendrelig_': 'Attended a religious service', 'discusshealth_': 'Discussed health with someone',
}
BIG_FIVE = [
    'is talkative', 'tends to find fault with others', 'does a thorough job', 'is depressed, blue',
    'is original, comes up with new ideas', 'is reserved', 'is helpful and unselfish with others',
    'can be somewhat careless', 'is relaxed, handles stress well', 'is curious about many different things',
    'is full of energy', 'starts quarrels with others', 'is a reliable worker', 'can be tense',
    'is ingenious, a deep thinker', 'generates a lot of enthusiasm', 'has a forgiving nature',
    'tends to be disorganized', 'worries a lot', 'has an active imagination', 'tends to be quiet',
    'is generally trusting', 'tends to be lazy', 'is emotionally stable, not easily upset', 'is inventive',
    'has an assertive personality', 'can be cold and aloof', 'perseveres until the task is finished',
    'can be moody', 'values artistic, aesthetic experiences', 'is sometimes shy, inhibited',
    'is considerate and kind to almost everyone', 'does things efficiently', 'remains calm in tense situations',
    'prefers work that is routine', 'is outgoing, sociable', 'is sometimes rude to others',
    'makes plans and follows through with them', 'gets nervous easily', 'likes to reflect, play with ideas',
    'has few artistic interests', 'likes to cooperate with others', 'is easily distracted',
    'is sophisticated in art, music, or literature',
]
SELF_ESTEEM = [
    'On the whole, I am satisfied with myself.', 'At times I think I am no good at all.',
    'I feel that I have a number of good qualities.', 'I am able to do things as well as most other people.',
    'I feel I do not have much to be proud of.', 'I certainly feel useless at times.',
    "I feel that I'm a person of worth, at least on an equal plane with others.",
    'I wish I could have more respect for myself.', 'All in all, I am inclined to feel that I am a failure.',
    'I take a positive attitude toward myself.',
]
STRESS = {                                      # item 7 is not in the data
    1: 'been upset because of something that happened unexpectedly',
    2: 'felt that you were unable to control the important things in your life',
    3: 'felt nervous and stressed', 4: 'felt confident about your ability to handle your personal problems',
    5: 'felt that things were going your way', 6: 'found that you could not cope with all the things that you had to do',
    8: 'felt that you were on top of things', 9: 'been angered because of things that were outside of your control',
    10: 'felt difficulties were piling up so high that you could not overcome them',
}


def question_bank():
    """column stem -> (question text, options). The surveys it was asked in are read from the data."""
    bank = {stem: (f'{ACTIVITY} {what}', FREQUENCY) for stem, what in ACTIVITIES.items()}
    bank['polparty_1_'] = ('Generally speaking, do you usually think of yourself as a Republican, a Democrat, an Independent, or what?', PARTY)
    bank['nap_'] = ('How often do you take naps?', NAPS)
    for i, text in enumerate(BIG_FIVE, start=1):
        bank[f'BigFive_{i}_'] = (f'How much do you agree with this statement? I see myself as someone who {text}.', AGREE)
    for i, text in enumerate(SELF_ESTEEM, start=1):
        bank[f'SelfEsteem_{i}_'] = (f'How much do you agree with this statement? {text}', AGREE)
    for i, text in STRESS.items():
        bank[f'Stress_{i}_'] = (f'In the last month, how often have you {text}?', OFTEN)
    return bank


def surveys_asked(basic, stem):
    return sorted(int(c[len(stem):]) for c in basic.columns if c.startswith(stem) and c[len(stem):].isdigit())


def build(basic, friends):
    """One record per student, question and pair of surveys in a row that asked it."""
    records = []
    for stem, (question, options) in question_bank().items():
        asked = surveys_asked(basic, stem)
        for earlier, now in zip(asked, asked[1:]):
            before = basic[f'{stem}{earlier}'].replace(SAME_OPTION)
            after = basic[f'{stem}{now}'].replace(SAME_OPTION)
            for s in basic.index[before.isin(options) & after.isin(options)]:
                named = sorted(friends.get(now, {}).get(int(s), ()))
                shown = [before[f] for f in named if before.get(f) in options]
                records.append({'student': int(s), 'question': stem, 'survey': now,
                                'messages': [{'role': 'system', 'content': SYSTEM},
                                             {'role': 'user', 'content': prompt(basic.loc[s], question, options, now, before[s], shown)},
                                             {'role': 'assistant', 'content': after[s]}]})
    return records


def old_groups(folder):
    """The train / valid / test students of the first model, so the split stays the same."""
    return {name: {json.loads(line)['student'] for line in (folder / f'{name}_details.jsonl').read_text().splitlines()}
            for name in ['train', 'valid', 'test']}


def main():
    data, old, out = sys.argv[1], Path(sys.argv[2]), Path(sys.argv[3])
    basic = pd.read_csv(data + '/BasicSurvey.csv', low_memory=False).set_index('egoid')
    net = pd.read_csv(data + '/NetWorkSurvey.csv', low_memory=False)
    records = build(basic, friends_by_survey(net, basic.index))
    groups = old_groups(old)
    held_out = groups['valid'] | groups['test']
    rng = np.random.default_rng(SEED)
    out.mkdir(parents=True, exist_ok=True)
    for name, cap in PER_QUESTION.items():
        # A student the first model never met (they skipped its three questions) joins training.
        rows = [r for r in records if (r['student'] in groups['valid'] if name == 'valid' else r['student'] not in held_out)]
        kept = []
        for stem in question_bank():
            mine = [r for r in rows if r['question'] == stem]
            kept += [mine[i] for i in rng.permutation(len(mine))[:cap]]
        kept = [kept[i] for i in rng.permutation(len(kept))]
        (out / f'{name}.jsonl').write_text('\n'.join(json.dumps({'messages': r['messages']}) for r in kept) + '\n')
        print(f'{name:5s} questions={len({r["question"] for r in kept}):3d} students={len({r["student"] for r in kept}):4d} '
              f'examples={len(kept):5d} (from {len(rows)} available)')
    assert not {r['student'] for r in records if r['student'] in groups['test']} - groups['test']


if __name__ == '__main__':
    main()
