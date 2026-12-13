"""Merge translated batches into final overrides, with sanity checks."""
import json, os, glob, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WORK = os.path.join(ROOT, 'work')
FINAL = os.path.join(WORK, 'final')
os.makedirs(FINAL, exist_ok=True)

idx = json.load(open(os.path.join(WORK, 'idx.json'), encoding='utf-8'))
idx2_path = os.path.join(WORK, 'idx2.json')
idx2 = json.load(open(idx2_path, encoding='utf-8')) if os.path.exists(idx2_path) else {}
idx3_path = os.path.join(WORK, 'idx3.json')
idx3 = json.load(open(idx3_path, encoding='utf-8')) if os.path.exists(idx3_path) else {}
full_src = os.path.join(WORK, 'full', 'dict.json')
if os.path.exists(full_src):
    full_dict = json.load(open(full_src, encoding='utf-8'))
else:
    full_dict = None
dicts = json.load(open(os.path.join(WORK, 'dict.json'), encoding='utf-8'))
base = dicts['base']
if full_dict:
    base = dict(base)
    base.update(full_dict.get('base') or {})

overrides = {}
# hand-written files (key -> ru)
for f in sorted(glob.glob(os.path.join(WORK, 'trans', '[0-9][0-9]_*.json'))):
    overrides.update(json.load(open(f, encoding='utf-8')))

missing_batches = []
problems = []
files_glob = (glob.glob(os.path.join(WORK, 'trans', 'tr_*.json'))
              + glob.glob(os.path.join(WORK, 'trans', 'tr2_*.json'))
              + glob.glob(os.path.join(WORK, 'trans', 'tr3_*.json')))
for f in sorted(files_glob):
    name = os.path.basename(f)
    if name.startswith('tr3_'):
        mapping = idx3
    elif name.startswith('tr2_'):
        mapping = idx2
    else:
        mapping = idx
    try:
        d = json.load(open(f, encoding='utf-8'))
    except Exception as e:
        problems.append('%s: invalid JSON: %s' % (name, e))
        continue
    for i, v in d.items():
        k = mapping.get(str(i))
        if k is None:
            problems.append('%s: unknown index %s' % (name, i))
            continue
        if not isinstance(v, str) or not v.strip():
            problems.append('%s: empty translation for %s' % (name, i))
            continue
        overrides[k] = v

# manual corrections come last and win over batch output
fixes_path = os.path.join(FINAL, 'manual_fixes.json')
if os.path.exists(fixes_path):
    fixes = json.load(open(fixes_path, encoding='utf-8'))
    overrides.update(fixes)
    print('manual fixes applied:', len(fixes))

# targeted substring replacements inside already translated values
tf_path = os.path.join(FINAL, 'text_fixes.json')
if os.path.exists(tf_path):
    applied_tf = 0
    for key, old, new in json.load(open(tf_path, encoding='utf-8')):
        v = overrides.get(key)
        if v and old in v:
            overrides[key] = v.replace(old, new)
            applied_tf += 1
        elif v:
            print('  ! text fix not applicable:', key, '| missing:', old)
    print('text fixes applied:', applied_tf)

# placeholder sanity check
ph = re.compile(r'\{[^}]*\}')
glued = re.compile(r'(?<=[A-Za-zА-Яа-яЁё0-9])\{|(?<=\})(?=[A-Za-zА-Яа-яЁё])')

fixed_space = 0
for k, v in list(overrides.items()):
    src = base.get(k) or k
    a = sorted(ph.findall(src))
    b = sorted(ph.findall(v))
    if a != b:
        problems.append('placeholder mismatch: %r -> %r' % (k[:40], v[:60]))
    v2 = glued.sub(lambda m: ' ' + m.group(0), v)
    if v2 != v:
        fixed_space += 1
        overrides[k] = v2

out = os.path.join(FINAL, 'overrides.json')
json.dump(overrides, open(out, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print('overrides:', len(overrides), 'written to', out)
print('placeholder/space fixes applied:', fixed_space)
print('problems:', len(problems))
for p in problems[:20]:
    print('  !', p)

# completeness report per batch
all_files = (glob.glob(os.path.join(WORK, 'trans', 'tr_*.json'))
             + glob.glob(os.path.join(WORK, 'trans', 'tr2_*.json'))
             + glob.glob(os.path.join(WORK, 'trans', 'tr3_*.json')))
for f in sorted(all_files):
    name = os.path.basename(f)
    m3 = re.match(r'tr3_(\d+)', name)
    m2 = re.match(r'tr2_(\d+)', name)
    if m3:
        batch = os.path.join(WORK, 'batches3', 'batch3_%s.tsv' % m3.group(1))
    elif m2:
        batch = os.path.join(WORK, 'batches2', 'batch2_%s.tsv' % m2.group(1))
    else:
        batch = os.path.join(WORK, 'batches', 'batch_%s.tsv' % re.search(r'tr_(\d+)', name).group(1))
    total = sum(1 for _ in open(batch, encoding='utf-8'))
    got = len(json.load(open(f, encoding='utf-8')))
    flag = '' if got == total else '  <-- INCOMPLETE'
    print('%-14s %3d/%3d%s' % (name, got, total, flag))
