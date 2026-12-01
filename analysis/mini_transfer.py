"""Does the trained model carry over to questions it was never trained on?

    python analysis/mini_transfer.py DATA_FOLDER MINI_FOLDER results/mini_transfer_NAME.json --model MODEL [--adapter ADAPTER_FOLDER]

The model was trained on three questions: beer, wine or liquor, and political party. A
model can look good on those simply because it learned those three. So here it answers
questions that never appeared in training, for students who never appeared in training:

    caffeine    same answer scale as beer, but most students have it often
    tobacco     same answer scale as beer, but nearly all students say "Not at all"
    marijuana   a different kind of question (an opinion) with a different scale

The wording of the caffeine and tobacco questions is written here and may not match the
study's questionnaire exactly. The marijuana wording comes from the questionnaire.

For each question the same things are measured on the model's answers and on what the
students really said. Only aggregate figures are written.
"""
import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd
from mlx_lm import batch_generate, load
from mlx_lm.sample_utils import make_sampler

from mini_build import ACTIVITY, friends_by_survey, prompt
from score_controls import any_two, plurality
from simulate_claude import FREQUENCY, SYSTEM, parse

SEED = 20261130
MARIJUANA = ['Strongly favor', 'Favor', 'Oppose', 'Strongly oppose']
# name -> (column stem, question, options, surveys in which it was asked)
UNSEEN = {
    'caffeine': ('usecaffine_', ACTIVITY + ' Had drinks with caffeine', FREQUENCY, range(1, 9)),
    'tobacco': ('usetobacco_', ACTIVITY + ' Used tobacco', FREQUENCY, range(1, 9)),
    'marijuana': ('marijuana_', 'Do you favor or oppose the legalization of the use of marijuana?', MARIJUANA, range(1, 3)),
    'health': ('Health_', 'In general, how would you describe your health?', ['Excellent', 'Good', 'Fair', 'Poor'], range(1, 9)),
}


def build(basic, friends, students, describe=None):
    records = []
    for name, (stem, question, options, surveys) in UNSEEN.items():
        for now in list(surveys)[1:]:
            before, after = basic[f'{stem}{now - 1}'], basic[f'{stem}{now}']
            for s in students:
                if before.get(s) not in options or after.get(s) not in options:
                    continue
                named = sorted(friends.get(now, {}).get(s, ()))
                shown = [before[f] for f in named if before.get(f) in options]
                records.append({'question': name, 'survey': now, 'own': before[s], 'shown': shown, 'answer': after[s],
                                'text': prompt(basic.loc[s], question, options, now, before[s], shown,
                                               extra=describe(basic.loc[s]) if describe else ())})
    return records


def measure(records, answers):
    pairs = [(r, a) for r, a in zip(records, answers) if a is not None]
    out = {'answers': len(pairs), 'changed': np.mean([a != r['own'] for r, a in pairs])}
    differed = [(r, a) for r, a in pairs if plurality(r['shown']) not in (None, r['own'])]
    if differed:
        switched = np.mean([a == plurality(r['shown']) for r, a in differed])
        kept = np.mean([a == r['own'] for r, a in differed])
        out.update({'cases_where_own_differed_from_friends': len(differed), 'switched': switched, 'kept': kept, 'third': 1 - switched - kept})
    by_survey = {}
    for r, a in pairs:
        by_survey.setdefault(r['survey'], []).append(a)
    out['any_two_agree'] = np.mean([any_two(g) for g in by_survey.values() if len(g) > 1])
    options = UNSEEN[records[0]['question']][2]
    out['share_giving_each_option'] = {o: round(float(np.mean([a == o for _, a in pairs])), 3) for o in options}
    return {k: (round(float(v), 4) if isinstance(v, (float, np.floating)) else v) for k, v in out.items()}


def main():
    a = argparse.ArgumentParser()
    a.add_argument('data')
    a.add_argument('folder')
    a.add_argument('out')
    a.add_argument('--model', required=True)
    a.add_argument('--adapter')
    a.add_argument('--batch', type=int, default=32)
    a.add_argument('--rich', action='store_true', help='use the fuller student profile of mini_rich_build.py')
    args = a.parse_args()
    import mlx.core as mx
    mx.random.seed(SEED)
    basic = pd.read_csv(args.data + '/BasicSurvey.csv', low_memory=False).set_index('egoid')
    friends = friends_by_survey(pd.read_csv(args.data + '/NetWorkSurvey.csv', low_memory=False), basic.index)
    held_out = sorted({json.loads(line)['student'] for line in (Path(args.folder) / 'test_details.jsonl').read_text().splitlines()})
    describe = None
    if args.rich:
        from mini_rich_build import describer
        describe = describer(basic)
    records = build(basic, friends, held_out, describe)
    model, tokenizer = load(args.model, adapter_path=args.adapter)
    sampler = make_sampler(temp=1.0, top_p=0.95)
    answers = []
    for start in range(0, len(records), args.batch):
        chunk = records[start:start + args.batch]
        prompts = [tokenizer.apply_chat_template([{'role': 'system', 'content': SYSTEM}, {'role': 'user', 'content': r['text']}],
                                                 add_generation_prompt=True) for r in chunk]
        texts = batch_generate(model, tokenizer, prompts=prompts, max_tokens=16, sampler=sampler).texts
        answers += [parse(t, UNSEEN[r['question']][2]) for r, t in zip(chunk, texts)]
    result = {'model_name': args.model.split('/')[-1], 'trained_on_real_students': bool(args.adapter),
              'held_out_students': len(held_out), 'questions': {}}
    for name in UNSEEN:
        index = [i for i, r in enumerate(records) if r['question'] == name]
        rs, ans = [records[i] for i in index], [answers[i] for i in index]
        result['questions'][name] = {
            'examples': len(rs), 'unparsed': sum(x is None for x in ans),
            'matches_the_real_answer': round(float(np.mean([x == r['answer'] for r, x in zip(rs, ans)])), 4),
            'baseline_repeat_previous_answer': round(float(np.mean([r['own'] == r['answer'] for r in rs])), 4),
            'model': measure(rs, ans), 'real_students': measure(rs, [r['answer'] for r in rs])}
    Path(args.out).write_text(json.dumps(result, indent=1) + '\n')
    print(json.dumps(result, indent=1))


if __name__ == '__main__':
    main()
