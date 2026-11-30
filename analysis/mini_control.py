"""Does the trained model actually use the friends' answers?

    python analysis/mini_control.py DATA_FOLDER MINI_FOLDER results/mini_control.json --model MODEL --adapter ADAPTER_FOLDER

The trained model switches to its friends' most common answer about as often as real
students do. That alone proves nothing: it might ignore the friends line and simply drift
toward popular answers. So each test example that shows friends is run three ways:

    friends       the real friends' previous answers (as in training)
    non-friends   the previous answers of as many random non-friends
    nothing       the friends line removed

In all three we ask the SAME question: how often does the model give the answer that was
most common among the student's REAL friends? If the model uses the line, that should be
highest when the real friends are shown.

A second figure, for the two runs that show a list: how often does it give the most
common answer of whichever list it was shown?

Each example is answered several times so that chance matters less. Test students were
held out of training. Only aggregate figures are written.
"""
import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd
from mlx_lm import batch_generate, load
from mlx_lm.sample_utils import make_sampler

from mini_build import QUESTIONS, friends_by_survey, prompt
from score_controls import plurality
from score_labels import interval
from simulate_claude import SYSTEM, parse

SEED = 20261130


def variants(record, basic, friends, rng):
    """The three versions of one test example: (name, answers shown, prompt text)."""
    stem, question, options, _ = QUESTIONS[record['question']]
    student, now = record['student'], record['survey']
    before = basic[f'{stem}{now - 1}']
    named = friends.get(now, {}).get(student, set())
    pool = [s for s in before.index[before.isin(options)] if s != student and s not in named]
    strangers = [before[s] for s in rng.choice(pool, len(record['shown']), replace=False)]
    out = []
    for name, shown in [('friends', record['shown']), ('non-friends', strangers), ('nothing', [])]:
        out.append((name, shown, prompt(basic.loc[student], question, options, now, record['own'], shown)))
    return out


def main():
    a = argparse.ArgumentParser()
    a.add_argument('data')
    a.add_argument('folder')
    a.add_argument('out')
    a.add_argument('--model', required=True)
    a.add_argument('--adapter')
    a.add_argument('--repeats', type=int, default=5)
    a.add_argument('--batch', type=int, default=32)
    args = a.parse_args()
    import mlx.core as mx
    mx.random.seed(SEED)
    rng = np.random.default_rng(SEED)
    basic = pd.read_csv(args.data + '/BasicSurvey.csv', low_memory=False).set_index('egoid')
    friends = friends_by_survey(pd.read_csv(args.data + '/NetWorkSurvey.csv', low_memory=False), basic.index)
    records = [json.loads(line) for line in (Path(args.folder) / 'test_details.jsonl').read_text().splitlines()]
    # Keep the cases that can show an effect: friends were shown, they had one most common
    # answer, and it differed from the student's own previous answer.
    records = [r for r in records if plurality(r['shown']) not in (None, r['own'])]

    jobs = []                                   # (record, variant name, answers shown, prompt)
    for r in records:
        for name, shown, text in variants(r, basic, friends, rng):
            jobs += [(r, name, shown, text)] * args.repeats
    model, tokenizer = load(args.model, adapter_path=args.adapter)
    sampler = make_sampler(temp=1.0, top_p=0.95)
    answers = []
    for start in range(0, len(jobs), args.batch):
        chunk = jobs[start:start + args.batch]
        prompts = [tokenizer.apply_chat_template([{'role': 'system', 'content': SYSTEM}, {'role': 'user', 'content': text}],
                                                 add_generation_prompt=True) for _, _, _, text in chunk]
        texts = batch_generate(model, tokenizer, prompts=prompts, max_tokens=16, sampler=sampler).texts
        answers += [parse(t, QUESTIONS[r['question']][2]) for (r, _, _, _), t in zip(chunk, texts)]
        if (start // args.batch) % 20 == 0:
            print(start + len(chunk), 'of', len(jobs), flush=True)

    result = {'model_name': args.model.split('/')[-1], 'trained_on_real_students': bool(args.adapter),
              'cases': len(records), 'answers_per_case_and_version': args.repeats, 'versions': {}}
    for name in ['friends', 'non-friends', 'nothing']:
        rows = [(r, shown, ans) for (r, n, shown, _), ans in zip(jobs, answers) if n == name and ans]
        to_real_friends = [ans == plurality(r['shown']) for r, _, ans in rows]
        kept = [ans == r['own'] for r, _, ans in rows]
        entry = {'gave_real_friends_common_answer': round(float(np.mean(to_real_friends)), 4),
                 'gave_real_friends_common_answer_95': interval(to_real_friends),
                 'kept_own_previous_answer': round(float(np.mean(kept)), 4)}
        listed = [ans == plurality(shown) for r, shown, ans in rows if plurality(shown) not in (None, r['own'])]
        if listed:
            entry['gave_common_answer_of_the_list_shown'] = round(float(np.mean(listed)), 4)
        result['versions'][name] = entry
    real = [r['answer'] == plurality(r['shown']) for r in records]
    result['real_students_gave_friends_common_answer'] = round(float(np.mean(real)), 4)
    Path(args.out).write_text(json.dumps(result, indent=1) + '\n')
    print(json.dumps(result, indent=1))


if __name__ == '__main__':
    main()
