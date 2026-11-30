"""Simulate NetHealth wave-2 students one at a time and record their answers.

Each request describes one student with the same three recorded characteristics the
benchmark's NetHealth tasks use (gender, race, home region) and asks one question with the
wording and options of the wave-2 questionnaire. Requests go through the `claude` command
line tool in print mode with no tools, no settings and no session history.

    python analysis/simulate_claude.py DATA_FOLDER OUT.jsonl [--limit N]
"""
import argparse
import json
import subprocess
import tempfile
import threading
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

ACTIVITY = 'For the items below, indicate how often you did each item during the Fall 2015 semester?\n\n'
FREQUENCY = ['Three times a week or more', '1-2 times a week', '1-2 times a month', 'Less than 1-2 times a month', 'Not at all']
ITEMS = {
    'usebeer_2': (ACTIVITY + 'Drank beer', FREQUENCY),
    'usewine_2': (ACTIVITY + 'Drank wine or liquor', FREQUENCY),
    'polparty_1_2': ('Generally speaking, do you usually think of yourself as a Republican, a Democrat, an Independent, or what?',
                     ['Republican', 'Democrat', 'Independent', 'Other', 'No preference']),
    'marijuana_2': ('Do you favor or oppose the legalization of the use of marijuana?',
                    ['Strongly favor', 'Favor', 'Oppose', 'Strongly oppose', 'Not sure']),
    'gaymarriage_2': ('Do you agree that homosexual couples should have the right to marry one another?',
                      ['Strongly agree', 'Agree', 'Neither agree nor disagree', 'Disagree', 'Strongly disagree', 'Not sure']),
}
PROFILE = [('gender_1', 'Gender recorded at entry'), ('race_1', 'Source race or student-origin category'),
           ('RegionUS', 'US home-address region recorded at entry')]
SYSTEM = 'You answer survey questions in character. Reply with only the selected option. No commentary.'
TEMPLATE = '''You are being asked to role-play as a specific individual with the following characteristics:

Country: United States
Date: February 2016

Demographics:
{demographics}
{friends}
Please answer the following survey question AS THIS PERSON, considering how their demographics, values, and life circumstances would shape their response. Think carefully about how someone with these characteristics would authentically respond.

Question: {question}

Options:
{options}

Please respond with ONLY your selected answer from the options above. Choose exactly one option and use the exact text as it appears.

Your answer:'''


FRIENDS = '''
{heading}:
{sentence}
{answers}
'''

# How the people whose answers are shown get described to the model.
# name -> (heading, sentence introducing the answers, word used for each person)
# The 'friends' entry is the wording every earlier run used. The label control shows the
# SAME answers under a different entry, so any change in behaviour comes from the words alone.
LABELS = {
    'friends': ('Friends',
                'The students this person named as friends at university answered this same question as follows:',
                'Friend'),
    # Stronger tie: does more closeness mean more copying?
    'close': ('Closest friends',
              'The students this person named as their closest friends at university answered this same question as follows:',
              'Close friend'),
    # No tie: does the word "friend" add anything over plain "other students"?
    'students': ('Other students',
                 'Some other students at the same university answered this same question as follows:',
                 'Student'),
    # Negative tie: can the model ever move away from what it is shown?
    'disliked': ('Disliked students',
                 'The students this person said they dislike at university answered this same question as follows:',
                 'Disliked student'),
}


# A second way to present friends: as people the student knows, not a list of answers.
# Each friend is described with two facts the real student reported about them
# (how close they are, how often they are in contact). The answers shown are the same
# as in the list version. The text only describes the situation; it never says how
# much a friend's view should count, because that is what the run measures.
HISTORY = '''
Friendships:
During the first semester this person became friends with the students below and spends time with them. From everyday conversation, this person knows how each of them would answer this same question.
{answers}
'''
CLOSE_WORDS = {'EspeciallyClose': 'An especially close friend', 'MerelyClose': 'A close friend',
               'LessThanClose': 'A friend they are not very close to', 'Distant': 'A distant friend'}
FREQ_WORDS = {'Daily': 'in contact daily', 'Weekly': 'in contact weekly', 'Monthly': 'in contact monthly',
              'LessThanMonthly': 'in contact less than once a month'}


EARLIER = '''
Earlier answer:
When first asked this same question, this person answered: {answer}
'''


# Says that time has gone by since the earlier answer. Real students gave their first
# answer the summer before university and their second after one semester, and about a
# third of them changed to something that was neither their own answer nor their friends'.
# The text states only facts about the gap. It never says that people change, because
# whether the simulated student changes is what the run measures.
PASSAGE = '''
Time since then:
That earlier answer was given in the summer of 2015, before this person arrived at university. It is now February 2016. In between they have spent a full semester living away from home in a dorm, with new classes, a new routine and new people around them.
'''


def roster(folder):
    net = pd.read_csv(folder + '/NetWorkSurvey.csv', low_memory=False)
    basic = pd.read_csv(folder + '/BasicSurvey.csv', low_memory=False).set_index('egoid')
    e = net[(net.wave == 'Wave2') & net.alterid.isin(basic.index) & (net.friend == True)][['egoid', 'alterid']]
    e = e[e.egoid != e.alterid]
    ties = {}
    for a, b in pd.DataFrame(np.sort(e.to_numpy(), axis=1)).drop_duplicates().to_numpy():
        ties.setdefault(int(a), []).append(int(b))
        ties.setdefault(int(b), []).append(int(a))
    return basic, np.unique(e.to_numpy()), ties


def tie_details(folder):
    """(student, friend) -> a short description of the friend, in the student's own ratings.

    If only the friend named the student, the friend's ratings are used instead.
    """
    net = pd.read_csv(folder + '/NetWorkSurvey.csv', low_memory=False)
    rows = net[(net.wave == 'Wave2') & (net.friend == True) & (net.egoid != net.alterid)]
    details = {}
    for ego, alter, close, freq in rows[['egoid', 'alterid', 'close', 'freq']].itertuples(index=False):
        words = CLOSE_WORDS.get(close, 'A friend')
        if freq in FREQ_WORDS:
            words += ', ' + FREQ_WORDS[freq]
        details[(int(ego), int(alter))] = words          # the student's own rating wins
        details.setdefault((int(alter), int(ego)), words)
    return details


def prompt(row, item, friend_answers=None, own=None, label='friends', described=None, passage=False):
    """`described`, when given, holds one description per friend and switches to the history wording."""
    lines = ['- University cohort: Entered the University of Notre Dame in fall 2015']
    lines += [f'- {label}: {row[col]}' for col, label in PROFILE if pd.notna(row[col])]
    question, options = ITEMS[item]
    friends = ''
    if friend_answers and described:
        friends = HISTORY.format(answers='\n'.join(f'- {d}: {a}' for d, a in zip(described, friend_answers)))
    elif friend_answers:
        heading, sentence, person = LABELS[label]
        friends = FRIENDS.format(heading=heading, sentence=sentence,
                                 answers='\n'.join(f'- {person} {i}: {a}' for i, a in enumerate(friend_answers, 1)))
    if own:
        friends = EARLIER.format(answer=own) + (PASSAGE if passage else '') + friends
    return TEMPLATE.format(demographics='\n'.join(lines), friends=friends, question=question,
                           options='\n'.join('  - ' + o for o in options))


def parse(text, options):
    cleaned = text.strip().strip('"\'.*- ').casefold()
    exact = [o for o in options if o.casefold() == cleaned]
    if exact:
        return exact[0]
    inside = [o for o in options if o.casefold() in cleaned]
    return max(inside, key=len) if inside else None


def ask(text, model, workdir):
    out = subprocess.run(
        ['claude', '-p', '--model', model, '--tools', '', '--strict-mcp-config', '--setting-sources', '',
         '--no-session-persistence', '--system-prompt', SYSTEM, '--output-format', 'json'],
        input=text, capture_output=True, text=True, cwd=workdir, timeout=120)
    reply = json.loads(out.stdout)
    if reply.get('is_error'):
        raise RuntimeError(str(reply.get('result'))[:200])
    return reply['result'], next(iter(reply.get('modelUsage', {})), model)


def main():
    a = argparse.ArgumentParser()
    a.add_argument('folder')
    a.add_argument('out')
    a.add_argument('--model', default='haiku')
    a.add_argument('--limit', type=int)
    a.add_argument('--workers', type=int, default=8)
    a.add_argument('--control', choices=['strangers', 'dose', 'anchor'],
                   help='strangers: show answers of random non-friends instead of friends. '
                        'dose: show four made-up friend answers, 0, 2 or 4 of which disagree with the student\'s own earlier answer. '
                        'anchor: show real friends\' answers and also the student\'s own earlier answer. All need --friends-from.')
    a.add_argument('--label', choices=sorted(LABELS), default='friends',
                   help='how the people whose answers are shown are described. The answers shown stay the same; '
                        'only the wording changes. Needs --friends-from.')
    a.add_argument('--encoding', choices=['list', 'history'], default='list',
                   help='list: friends are a labelled list of answers (every earlier run). '
                        'history: friends are described as people the student knows, with real closeness and contact. '
                        'Can be combined with --control anchor. Needs --friends-from.')
    a.add_argument('--passage', action='store_true',
                   help='also say that a semester of university has passed since the earlier answer. Needs --control anchor.')
    a.add_argument('--seed', type=int, default=20261122)
    a.add_argument('--friends-from', help='answers file from the previous round; each student is shown what their friends answered in it')
    args = a.parse_args()
    if args.encoding == 'history' and (args.control in ('strangers', 'dose') or args.label != 'friends'):
        a.error('--encoding history describes real friends, so it cannot be used with strangers, dose or another label')
    if args.passage and args.control != 'anchor':
        a.error('--passage refers to the earlier answer, so it needs --control anchor')
    basic, students, ties = roster(args.folder)
    details = tie_details(args.folder) if args.encoding == 'history' else {}
    everyone = [int(s) for s in students]
    item_number = {item: i for i, item in enumerate(ITEMS)}
    previous = {}
    if args.friends_from:
        for r in map(json.loads, Path(args.friends_from).read_text().splitlines()):
            if r['answer']:
                previous[(r['egoid'], r['item'])] = r['answer']
    if args.limit:
        students = np.random.default_rng(7).choice(students, args.limit, replace=False)
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    done = set()
    if out.exists():
        done = {(r['egoid'], r['item']) for r in map(json.loads, out.read_text().splitlines()) if r['answer']}
    todo = [(int(s), item) for s in students for item in ITEMS if (int(s), item) not in done]
    print(f'students={len(students)} requests to send={len(todo)} already done={len(done)}', flush=True)
    lock = threading.Lock()
    workdir = tempfile.mkdtemp(prefix='nh_claude_')
    counts = {'ok': 0, 'unparsed': 0, 'error': 0}

    def run(job):
        student, item = job
        named = [f for f in sorted(ties.get(student, [])) if (f, item) in previous]
        shown = [previous[(f, item)] for f in named] if previous else None
        described = [details.get((student, f), 'A friend') for f in named] if details else None
        own, extra = None, {}
        rng = np.random.default_rng([args.seed, student, item_number[item]])
        if args.control == 'strangers' and shown:
            friends = set(ties.get(student, []))
            pool = [s for s in everyone if s != student and s not in friends and (s, item) in previous]
            shown = [previous[(int(s), item)] for s in rng.choice(pool, len(shown), replace=False)]
        elif args.control == 'dose':
            earlier = previous.get((student, item))
            if not earlier:
                return
            target = str(rng.choice([o for o in ITEMS[item][1] if o != earlier]))
            k = int(rng.choice([0, 2, 4]))
            shown = [target] * k + [earlier] * (4 - k)
            rng.shuffle(shown)
            extra = {'earlier': earlier, 'target': target, 'disagreeing': k}
        elif args.control == 'anchor':
            own = previous.get((student, item))
            extra = {'earlier': own}
        text = prompt(basic.loc[student], item, shown, own, args.label, described, args.passage)
        record = {'egoid': student, 'item': item, 'answer': None, 'raw': None, 'model': None,
                  'friends_shown': len(shown) if shown else 0, 'shown': shown, 'control': args.control, 'label': args.label, 'encoding': args.encoding, 'passage': args.passage, **extra}
        for _ in range(2):
            try:
                record['raw'], record['model'] = ask(text, args.model, workdir)
            except Exception as error:
                record['raw'] = 'ERROR ' + str(error)[:200]
                continue
            record['answer'] = parse(record['raw'], ITEMS[item][1])
            if record['answer']:
                break
        key = 'ok' if record['answer'] else ('error' if str(record['raw']).startswith('ERROR') else 'unparsed')
        with lock:
            counts[key] += 1
            with out.open('a') as f:
                f.write(json.dumps(record) + '\n')
            total = sum(counts.values())
            if total % 200 == 0:
                print(total, counts, flush=True)

    with ThreadPoolExecutor(args.workers) as pool:
        list(pool.map(run, todo))
    print('finished', counts, flush=True)


if __name__ == '__main__':
    main()
