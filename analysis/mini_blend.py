"""Make a weaker version of a trained adapter, to test whether less training forgets less.

    python analysis/mini_blend.py ADAPTER_FOLDER OUT_FOLDER [--step STEP] [--strength STRENGTH]

Training on three questions made the bigger model better on those questions and worse on
others (it forgot things it knew). Two cheap ways to keep some of the gain with less of
the damage:

    train less   use the adapter saved at an earlier step      --step 200
    blend        use the final adapter at part strength        --strength 0.5

Why blending is one number. Training does not change the model's own weights W. It
learns a small correction D and the model then uses

    W + scale * D

`scale` is stored in adapter_config.json. Multiplying it by a strength between 0 and 1
gives a model part of the way from the original (strength 0) to the trained one
(strength 1). Nothing is retrained.

The output is a normal adapter folder, used with --adapter like any other. It holds
weights trained on student answers, so OUT_FOLDER must stay under data/.
"""
import argparse
import json
import shutil
from pathlib import Path


def main():
    a = argparse.ArgumentParser()
    a.add_argument('adapter')
    a.add_argument('out')
    a.add_argument('--step', type=int, help='use the adapter saved at this training step (default: the final one)')
    a.add_argument('--strength', type=float, default=1.0, help='1 = as trained, 0 = the original model')
    args = a.parse_args()
    source, out = Path(args.adapter), Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    weights = f'{args.step:07d}_adapters.safetensors' if args.step else 'adapters.safetensors'
    shutil.copy(source / weights, out / 'adapters.safetensors')
    config = json.loads((source / 'adapter_config.json').read_text())
    config['lora_parameters']['scale'] *= args.strength
    (out / 'adapter_config.json').write_text(json.dumps(config, indent=4) + '\n')
    print(f'{out}: weights from {weights}, scale {config["lora_parameters"]["scale"]}')


if __name__ == '__main__':
    main()
