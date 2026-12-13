"""Split work/full/missing.tsv into translation batches."""
import json, os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WORK = os.path.join(ROOT, 'work')
SRC = os.path.join(WORK, 'full', 'missing.tsv')
OUT = os.path.join(WORK, 'batches3')
SIZE = int(sys.argv[1]) if len(sys.argv) > 1 else 180

os.makedirs(OUT, exist_ok=True)
rows = []
for line in open(SRC, encoding='utf-8'):
    line = line.rstrip('\n')
    if not line:
        continue
    k, _, en = line.partition('\t')
    rows.append((k, en))

idx = {}
files = []
for bi in range(0, len(rows), SIZE):
    chunk = rows[bi:bi + SIZE]
    num = bi // SIZE + 1
    fn = os.path.join(OUT, 'batch3_%02d.tsv' % num)
    with open(fn, 'w', encoding='utf-8') as f:
        for k, en in chunk:
            i = len(idx) + 1
            idx[str(i)] = k
            f.write('%d\t%s\n' % (i, en))
    files.append(fn)

json.dump(idx, open(os.path.join(WORK, 'idx3.json'), 'w', encoding='utf-8'), ensure_ascii=False)
print('rows:', len(rows), 'batches:', len(files))
for fn in files:
    print(' ', os.path.basename(fn), sum(1 for _ in open(fn, encoding='utf-8')))
