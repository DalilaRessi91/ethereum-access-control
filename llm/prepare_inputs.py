"""Build the LLM inputs: original (unflattened) benchmark sources with all comments
removed except the SPDX line. OpenZeppelin imports are kept as import statements.
Output: llm/inputs/<input_id>.sol and llm/inputs/index.csv (with SHA-256)."""
import csv, hashlib, os, re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'llm', 'inputs')


def strip_comments(src: str) -> str:
    out, i, n = [], 0, len(src)
    while i < n:
        c = src[i]
        if c in '"\'':  # string literal: copy verbatim
            j = i + 1
            while j < n and src[j] != c:
                j += 2 if src[j] == '\\' else 1
            out.append(src[i:j + 1]); i = j + 1
        elif src.startswith('//', i):
            j = src.find('\n', i)
            j = n if j < 0 else j
            if 'SPDX-License-Identifier' in src[i:j]:
                out.append(src[i:j])
            i = j
        elif src.startswith('/*', i):
            j = src.find('*/', i + 2)
            i = n if j < 0 else j + 2
        else:
            out.append(c); i += 1
    text = ''.join(out)
    lines = [l.rstrip() for l in text.split('\n')]
    cleaned = []
    for l in lines:  # collapse runs of blank lines left by removed comments
        if l == '' and cleaned and cleaned[-1] == '':
            continue
        cleaned.append(l)
    return '\n'.join(cleaned).strip() + '\n'


def main():
    os.makedirs(OUT, exist_ok=True)
    rows = list(csv.DictReader(open(os.path.join(ROOT, 'tool_inputs', 'inputs.csv'))))
    index = []
    for r in rows:
        text = strip_comments(open(os.path.join(ROOT, r['source'])).read())
        assert '//' not in text.replace('// SPDX', '') or 'http' in text, r['input_id']
        path = os.path.join(OUT, r['input_id'] + '.sol')
        open(path, 'w').write(text)
        index.append(dict(input_id=r['input_id'], dataset=r['dataset'], kind=r['kind'],
                          source=r['source'], chars=len(text),
                          sha256=hashlib.sha256(text.encode()).hexdigest()))
    with open(os.path.join(OUT, 'index.csv'), 'w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(index[0]))
        w.writeheader(); w.writerows(index)
    sizes = sorted(x['chars'] for x in index)
    print(len(index), 'inputs; chars min/median/max/total',
          sizes[0], sizes[len(sizes) // 2], sizes[-1], sum(sizes))


if __name__ == '__main__':
    main()
