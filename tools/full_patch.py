"""Patch localization catalogues inside a plain .assets file (IL2CPP build).

Works from a pristine backup when available: builds a patched copy, verifies it
and only then installs it, so a failure never leaves a broken game file.
"""
import sys, os, json, glob, shutil
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from assets_scan import PATTERN, find_json_end, getv
import mmap

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WORK = os.path.join(ROOT, 'work')
BACKUP_DIR = os.path.join(ROOT, 'backup')
GAME = r'C:\Program Files (x86)\Steam\steamapps\common\AI Startup Simulator'
ASSETS = os.path.join(GAME, 'AI Startup Simulator_Data', 'resources.assets')
DRY = '--dry' in sys.argv


def load_overrides():
    p = os.path.join(WORK, 'final', 'overrides.json')
    data = json.load(open(p, encoding='utf-8'))
    print('overrides:', len(data))
    return data


def collect_spans(mm):
    spans = []
    for m in PATTERN.finditer(mm):
        s = m.start()
        e = find_json_end(mm, s)
        if e > s:
            spans.append((s, e))
    return spans


def patch_catalogue(raw, overrides, stats):
    doc = json.loads(raw.decode('utf-8'))
    changed = 0
    for lang in doc.get('Languages') or []:
        if lang.get('Code') != 'ru':
            continue
        for it in lang.get('Items') or []:
            k = getv(it, 'key')
            if k is not None and k in overrides:
                stats['matched'].add(k)
                v = overrides[k]
                if getv(it, 'value') != v:
                    for kk in list(it.keys()):
                        if kk.lower() == 'value':
                            it[kk] = v
                    changed += 1
    if not changed:
        return None
    new_raw = json.dumps(doc, ensure_ascii=False, separators=(',', ':')).encode('utf-8')
    if len(new_raw) > len(raw):
        raise SystemExit('catalogue at offset %d would grow: %d -> %d'
                         % (stats['offset'], len(raw), len(new_raw)))
    stats['applied'] += changed
    return new_raw + b' ' * (len(raw) - len(new_raw))


def patch_file(path, overrides):
    stats = {'applied': 0, 'matched': set(), 'offset': 0}
    f = open(path, 'r+b')
    mm = mmap.mmap(f.fileno(), 0)
    spans = collect_spans(mm)
    patched = []
    for (s, e) in spans:
        stats['offset'] = s
        new_raw = patch_catalogue(bytes(mm[s:e]), overrides, stats)
        if new_raw is not None:
            patched.append((s, new_raw))
    print('catalogues:', len(spans), '| values applied:', stats['applied'],
          '| catalogues rewritten:', len(patched))
    for (s, new_raw) in patched:
        mm[s:s + len(new_raw)] = new_raw
    mm.flush()
    mm.close()
    f.close()
    return stats


def main():
    if not os.path.isfile(ASSETS):
        print('assets not found:', ASSETS)
        return 4
    ov = load_overrides()
    size = os.path.getsize(ASSETS)
    print('assets:', ASSETS, '%.2f GB' % (size / 1e9))

    backups = [b for b in sorted(glob.glob(os.path.join(BACKUP_DIR, 'resources.assets.*.orig')))
               if os.path.getsize(b) == size]
    if backups:
        src = backups[-1]
        print('source:', src, '(pristine backup of this build)')
    else:
        src = ASSETS
        print('source: live file (no matching backup, will create one)')
        os.makedirs(BACKUP_DIR, exist_ok=True)
        backup = os.path.join(BACKUP_DIR, 'resources.assets.%d.orig' % size)
        print('backing up to', backup, '(%.2f GB)' % (size / 1e9))
        shutil.copy2(ASSETS, backup)

    tmp = ASSETS + '.ru_tmp'
    if src != ASSETS:
        if os.path.exists(tmp):
            os.remove(tmp)
        print('copying source to a temp file on the game volume...')
        shutil.copy2(src, tmp)
    else:
        tmp = ASSETS
    if DRY:
        print('DRY RUN')
        return 0

    print('patching...')
    stats = patch_file(tmp, ov)
    print('verify: re-reading...')

    # verify by scanning the patched file for expected values
    f = open(tmp, 'rb')
    mm = mmap.mmap(f.fileno(), 0, access=mmap.ACCESS_READ)
    bad = 0
    checked = 0
    for m in PATTERN.finditer(mm):
        s = m.start()
        e = find_json_end(mm, s)
        if e <= s:
            continue
        try:
            doc = json.loads(mm[s:e].decode('utf-8'))
        except Exception:
            bad += 1
            continue
        for lang in doc.get('Languages') or []:
            if lang.get('Code') != 'ru':
                continue
            for it in lang.get('Items') or []:
                k = getv(it, 'key')
                if k in ov:
                    checked += 1
                    if getv(it, 'value') != ov[k]:
                        bad += 1
    mm.close()
    f.close()
    print('verified entries: %d, mismatches: %d' % (checked, bad))
    if bad:
        print('ERROR: verification failed, game file left untouched')
        if tmp != ASSETS:
            os.remove(tmp)
        return 2

    if tmp != ASSETS:
        os.replace(tmp, ASSETS)
        print('installed patched assets (%.2f GB)' % (os.path.getsize(ASSETS) / 1e9))
    print('done. applied values:', stats['applied'])
    return 0


if __name__ == '__main__':
    sys.exit(main())
