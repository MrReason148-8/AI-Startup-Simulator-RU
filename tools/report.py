"""Report localization coverage of an installed build against our overrides."""
import sys, os, json, re, glob
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gamepath import find_game
from patch_bundle import read_node, find_json_end

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WORK = os.path.join(ROOT, 'work')


def getv(o, name):
    for k in o:
        if k.lower() == name:
            return o[k]
    return None


def main():
    game = os.environ.get('RU_GAME')
    if game:
        bundle = None
        for dd in glob.glob(os.path.join(game, '*_Data')):
            c = os.path.join(dd, 'data.unity3d')
            if os.path.isfile(c):
                bundle = c
    else:
        found = find_game()
        if not found:
            print('game not found')
            return 4
        game, bundle = found
    print('game:', game)
    print('bundle:', bundle, '%.2f GB' % (os.path.getsize(bundle) / 1e9))

    try:
        b, node = read_node(bundle, 'resources.assets')
    except Exception as e:
        print('cannot read resources.assets:', e)
        return 3

    ru, base = {}, {}
    cats = 0
    for m in re.finditer(rb'\{\s*"Languages"\s*:\s*\[', node):
        s = m.start()
        e = find_json_end(node, s)
        try:
            doc = json.loads(node[s:e].decode('utf-8'))
        except Exception:
            continue
        cats += 1
        for lang in doc.get('Languages') or []:
            if lang.get('Code') == 'ru':
                for it in lang.get('Items') or []:
                    k = getv(it, 'key')
                    if k:
                        ru[k] = getv(it, 'value')

    for m in re.finditer(rb'\{\s*"Items"\s*:\s*\[', node):
        s = m.start()
        e = find_json_end(node, s)
        try:
            doc = json.loads(node[s:e].decode('utf-8'))
        except Exception:
            continue
        for it in doc.get('Items') or []:
            k = getv(it, 'key')
            if k:
                base[k] = getv(it, 'en')

    ov = {}
    final = os.path.join(WORK, 'final', 'overrides.json')
    if os.path.exists(final):
        ov = json.load(open(final, encoding='utf-8'))

    matched = [k for k in ov if k in ru]
    missing = [k for k in ov if k not in ru]
    not_covered = [k for k in base if k not in ov]
    needed = [k for k in not_covered if re.search(r'[A-Za-z\uac00-\ud7af]', base[k] or '')]

    print('catalogues:', cats)
    print('ru entries:', len(ru), '| base keys:', len(base))
    print('our overrides:', len(ov))
    print('  matched in build:', len(matched))
    print('  not present in build:', len(missing))
    print('keys with no translation yet:', len(needed))

    os.makedirs(WORK, exist_ok=True)
    out = os.path.join(WORK, 'missing_keys.tsv')
    with open(out, 'w', encoding='utf-8') as f:
        for k in needed:
            en = (base.get(k) or '').replace('\r', '').replace('\n', '\\n')
            f.write('%s\t%s\n' % (k.replace('\t', ' '), en))
    print('written:', out)
    return 0


if __name__ == '__main__':
    sys.exit(main())
