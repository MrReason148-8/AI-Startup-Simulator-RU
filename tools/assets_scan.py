"""Scan a plain Unity .assets file (IL2CPP build) for localization catalogues."""
import sys, os, json, re, mmap

PATTERN = re.compile(rb'\{\s*"Languages"\s*:\s*\[')
ITEMS = re.compile(rb'\{\s*"Items"\s*:\s*\[')


def find_json_end(buf, start):
    depth = 0
    i = start
    in_str = False
    esc = False
    n = len(buf)
    while i < n:
        c = buf[i]
        if in_str:
            if esc:
                esc = False
            elif c == 0x5C:
                esc = True
            elif c == 0x22:
                in_str = False
        else:
            if c == 0x22:
                in_str = True
            elif c == 0x7B:
                depth += 1
            elif c == 0x7D:
                depth -= 1
                if depth == 0:
                    return i + 1
        i += 1
    return -1


def scan(path):
    f = open(path, 'rb')
    size = os.path.getsize(path)
    mm = mmap.mmap(f.fileno(), 0, access=mmap.ACCESS_READ)
    cats, items = [], []
    for m in PATTERN.finditer(mm):
        s = m.start()
        e = find_json_end(mm, s)
        if e > s:
            cats.append((s, e))
    for m in ITEMS.finditer(mm):
        s = m.start()
        e = find_json_end(mm, s)
        if e > s:
            items.append((s, e))
    return f, mm, cats, items


def getv(o, name):
    for k in o:
        if k.lower() == name:
            return o[k]
    return None


if __name__ == '__main__':
    path = sys.argv[1] if len(sys.argv) > 1 else r'C:\Program Files (x86)\Steam\steamapps\common\AI Startup Simulator\AI Startup Simulator_Data\resources.assets'
    f, mm, cats, items = scan(path)
    print('file: %s (%.2f GB)' % (path, os.path.getsize(path) / 1e9))
    print('language catalogues:', len(cats))
    print('items catalogues:', len(items))

    ru = {}
    base = {}
    langs = set()
    for (s, e) in cats[:400]:
        try:
            doc = json.loads(mm[s:e].decode('utf-8'))
        except Exception:
            continue
        for lang in doc.get('Languages') or []:
            code = lang.get('Code')
            langs.add(code)
            if code == 'ru':
                for it in lang.get('Items') or []:
                    k = getv(it, 'key')
                    if k:
                        ru[k] = getv(it, 'value')
    for (s, e) in items[:400]:
        try:
            doc = json.loads(mm[s:e].decode('utf-8'))
        except Exception:
            continue
        for it in doc.get('Items') or []:
            k = getv(it, 'key')
            if k:
                base[k] = getv(it, 'en')

    print('languages present:', sorted(x for x in langs if x))
    print('ru entries:', len(ru), '| base keys:', len(base))

    ov_path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'work', 'final', 'overrides.json')
    if os.path.exists(ov_path):
        ov = json.load(open(ov_path, encoding='utf-8'))
        matched = [k for k in ov if k in ru]
        print('our overrides:', len(ov), '| matched in build:', len(matched))
    mm.close()
    f.close()
