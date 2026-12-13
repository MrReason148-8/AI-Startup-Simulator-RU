"""Extract all localization catalogues from a plain .assets file (IL2CPP build)."""
import sys, os, json, re, mmap
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from assets_scan import PATTERN, ITEMS, find_json_end, getv

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WORK = os.path.join(ROOT, 'work', 'full')

DEFAULT_ASSETS = r'C:\Program Files (x86)\Steam\steamapps\common\AI Startup Simulator\AI Startup Simulator_Data\resources.assets'


def main():
    path = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_ASSETS
    os.makedirs(WORK, exist_ok=True)
    f = open(path, 'rb')
    mm = mmap.mmap(f.fileno(), 0, access=mmap.ACCESS_READ)

    base, ru = {}, {}
    catalogs = []
    for m in PATTERN.finditer(mm):
        s = m.start()
        e = find_json_end(mm, s)
        if e <= s:
            continue
        try:
            doc = json.loads(mm[s:e].decode('utf-8'))
        except Exception:
            continue
        codes = [l.get('Code') for l in doc.get('Languages') or []]
        catalogs.append({'offset': s, 'length': e - s, 'codes': codes})
        for lang in doc.get('Languages') or []:
            if lang.get('Code') == 'ru':
                for it in lang.get('Items') or []:
                    k = getv(it, 'key')
                    if k:
                        ru[k] = getv(it, 'value')

    items_count = 0
    for m in ITEMS.finditer(mm):
        s = m.start()
        e = find_json_end(mm, s)
        if e <= s:
            continue
        try:
            doc = json.loads(mm[s:e].decode('utf-8'))
        except Exception:
            continue
        items_count += 1
        for it in doc.get('Items') or []:
            k = getv(it, 'key')
            if k:
                base[k] = getv(it, 'en')

    mm.close()
    f.close()

    ov_path = os.path.join(ROOT, 'work', 'final', 'overrides.json')
    ov = json.load(open(ov_path, encoding='utf-8')) if os.path.exists(ov_path) else {}

    print('catalogues:', len(catalogs), '| items catalogues:', items_count)
    print('ru entries:', len(ru), '| base keys:', len(base))
    print('overrides matched:', len([k for k in ov if k in ru]), '/', len(ov))

    missing = [k for k in base if k not in ov and re.search(r'[A-Za-z\uac00-\ud7af]', base[k] or '')]
    print('keys still needing translation:', len(missing))

    json.dump({'overrides': None}, open(os.path.join(WORK, 'placeholder.json'), 'w'))
    json.dump({'base': base, 'ru': ru, 'catalogs': catalogs}, open(os.path.join(WORK, 'dict.json'), 'w', encoding='utf-8'), ensure_ascii=False)

    with open(os.path.join(WORK, 'missing.tsv'), 'w', encoding='utf-8') as fh:
        for k in missing:
            en = (base.get(k) or k).replace('\r', '').replace('\n', '\\n').replace('\t', ' ')
            fh.write('%s\t%s\n' % (k.replace('\t', ' ').replace('\n', '\\n'), en))

    chars = sum(len(base.get(k) or '') for k in missing)
    print('missing chars:', chars)
    print('written:', os.path.join(WORK, 'missing.tsv'))


if __name__ == '__main__':
    main()
