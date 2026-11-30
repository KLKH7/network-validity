"""Test a small model on students it never saw, and set it beside what those students did.

    python analysis/mini_eval.py MINI_FOLDER results/mini_NAME.json --model MODEL [--adapter ADAPTER_FOLDER]

Run it once without --adapter (the model as downloaded) and once with it (the same model
after training on real students). The test students were held out of training.

For every test example the model gives one answer, sampled the way the rest of this
project samples. The same measurements are then taken on the model's answers and on the
real students' answers:

    matches the real answer   how often the model said exactly what the student said
    changed                   share whose answer differs from their own previous answer
    switched / kept / third   among students whose previous answer differed from their
                              friends' most common one
    moved away                on beer and wine, share who ended further from their friends
    any two agree             how alike the answers are across students (lower = more variety)
    drinking by survey round  the average position on the 0-to-1 scale, round by round

Only aggregate figures are written.
"""
import argparse
import collections
import json
from pathlib import Path

import numpy as np
from mlx_lm import batch_generate, load
from mlx_lm.sample_utils import make_sampler

from mini_build import QUESTIONS
from score_controls import any_two, plurality
from simulate_claude import FREQUENCY, parse

SEED = 20261130


def generate_answers(records, model, tokenizer, batch):
    sampler = make_sampler(temp=1.0, top_p=0.95)
    answers = []
    for start in range(0, len(records), batch):
        chunk = records[start:start + batch]
        prompts = [tokenizer.apply_chat_template(r['messages'][:2], add_generation_prompt=True) for r in chunk]
        texts = batch_generate(model, tokenizer, prompts=prompts, max_tokens=16, sampler=sampler).texts
        answers += [parse(text, QUESTIONS[r['question']][2]) for r, text in zip(chunk, texts)]
        if (start // batch) % 10 == 0:
            print(start + len(chunk), 'of', len(records), flush=True)
    return answers


def measure(records, answers):
    """Every measurement, for one set of answers (the model's, or the real students')."""
    pairs = [(r, a) for r, a in zip(records, answers) if a is not None]
    out = {'answers': len(pairs), 'changed': np.mean([a != r['own'] for r, a in pairs])}
    switched, kept, away = [], [], []
    for r, a in pairs:
        common = plurality(r['shown'])
        if common is None or common == r['own']:
            continue
        switched.append(a == common)
        kept.append(a == r['own'])
        if r['question'] in ('beer', 'wine'):
            place = FREQUENCY.index
            away.append(abs(place(a) - place(common)) > abs(place(r['own']) - place(common)))
    out.update({'cases_where_own_differed_from_friends': len(switched), 'switched': np.mean(switched),
                'kept': np.mean(kept), 'third': 1 - np.mean(switched) - np.mean(kept), 'moved_away': np.mean(away)})
    groups = collections.defaultdict(list)
    for r, a in pairs:
        groups[(r['question'], r['survey'])].append(a)
    out['any_two_agree'] = np.mean([any_two(g) for g in groups.values() if len(g) > 1])
    drinking = collections.defaultdict(list)
    for r, a in pairs:
        if r['question'] in ('beer', 'wine'):
            drinking[r['survey']].append(1 - FREQUENCY.index(a) / 4)       # 0 = not at all, 1 = three times a week
    out['drinking_by_survey_round'] = {k: round(float(np.mean(v)), 3) for k, v in sorted(drinking.items())}
    return {k: (round(float(v), 4) if isinstance(v, (float, np.floating)) else v) for k, v in out.items()}


def main():
    a = argparse.ArgumentParser()
    a.add_argument('folder')
    a.add_argument('out')
    a.add_argument('--model', required=True)
    a.add_argument('--adapter')
    a.add_argument('--batch', type=int, default=32)
    args = a.parse_args()
    import mlx.core as mx
    mx.random.seed(SEED)
    records = [json.loads(line) for line in (Path(args.folder) / 'test_details.jsonl').read_text().splitlines()]
    model, tokenizer = load(args.model, adapter_path=args.adapter)
    answers = generate_answers(records, model, tokenizer, args.batch)
    real = [r['answer'] for r in records]
    result = {'model_name': args.model.split('/')[-1], 'trained_on_real_students': bool(args.adapter),
              'test_examples': len(records), 'unparsed': sum(x is None for x in answers),
              'matches_the_real_answer': round(float(np.mean([x == y for x, y in zip(answers, real)])), 4),
              'baseline_repeat_previous_answer': round(float(np.mean([r['own'] == r['answer'] for r in records])), 4),
              'model': measure(records, answers), 'real_students': measure(records, real)}
    Path(args.out).write_text(json.dumps(result, indent=1) + '\n')
    print(json.dumps(result, indent=1))


if __name__ == '__main__':
    main()
