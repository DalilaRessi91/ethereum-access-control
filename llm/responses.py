"""Stored responses of the language models.

results/raw/llm/<model>__r<run>.jsonl holds one response per line: the record written by the run_*.py script, preceded by
the name of its file. The run scripts write one file per response in results/raw/llm/<model>/ (not versioned) and skip
those already present; `unpack` recreates these files from the .jsonl and `pack` collects them.

    python3 llm/responses.py unpack [model ...]     before querying a model again, to keep the stored responses
    python3 llm/responses.py pack [model ...]       after a run; the analysis reads only the .jsonl files
"""
import glob, json, os, re, sys
RAW = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'results', 'raw', 'llm')
NAME = re.compile(r'(.+)__r(\d+)(\.repaired)?\.json')  # rejected attempts (.error.json, .invalidN.json) are not collected


def read(model, run):
    """The (input, record) pairs of a repetition: the responses as received, then the repaired ones, which the analysis uses
    only for the inputs without another valid response."""
    path = os.path.join(RAW, f'{model}__r{run}.jsonl')
    lines = [json.loads(l) for l in open(path, encoding='utf-8')] if os.path.exists(path) else []
    for d in sorted(lines, key=lambda d: (d['file'].endswith('.repaired.json'), d['file'])):
        yield NAME.fullmatch(d.pop('file'))[1], d


def pack(models):
    for m in models or sorted(d for d in os.listdir(RAW) if os.path.isdir(os.path.join(RAW, d))):
        runs = {}
        for path in sorted(glob.glob(os.path.join(RAW, m, '*.json'))):
            x = NAME.fullmatch(os.path.basename(path))
            if x:
                runs.setdefault(x[2], []).append(path)
        for run, paths in sorted(runs.items()):
            out = os.path.join(RAW, f'{m}__r{run}.jsonl')
            old = sum(1 for _ in open(out, encoding='utf-8')) if os.path.exists(out) else 0
            if len(paths) < old:
                sys.exit(f'{os.path.basename(out)} has {old} responses and {m}/ only {len(paths)}: run unpack first')
            with open(out, 'w', encoding='utf-8') as fh:
                for p in paths:
                    fh.write(json.dumps({'file': os.path.basename(p), **json.load(open(p, encoding='utf-8'))}, ensure_ascii=False) + '\n')
            print(len(paths), 'responses ->', os.path.basename(out))


def unpack(models):
    for path in sorted(glob.glob(os.path.join(RAW, '*.jsonl'))):
        m = os.path.basename(path).rsplit('__r', 1)[0]
        if models and m not in models:
            continue
        os.makedirs(os.path.join(RAW, m), exist_ok=True)
        for l in open(path, encoding='utf-8'):
            d = json.loads(l); p = os.path.join(RAW, m, d.pop('file'))
            if not os.path.exists(p):
                json.dump(d, open(p, 'w'), indent=1)


if __name__ == '__main__':
    if len(sys.argv) < 2 or sys.argv[1] not in ('pack', 'unpack'):
        sys.exit(__doc__)
    {'pack': pack, 'unpack': unpack}[sys.argv[1]](sys.argv[2:])
