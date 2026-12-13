"""Build a distributable delta patch for the AI Startup Simulator localization."""
import sys, os, json, mmap, hashlib, shutil, zipfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from assets_scan import PATTERN, find_json_end

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DIST = os.path.join(ROOT, 'dist')
ORIG = os.path.join(ROOT, 'backup', 'resources.assets.4274098628.orig')
CUR = r'C:\Program Files (x86)\Steam\steamapps\common\AI Startup Simulator\AI Startup Simulator_Data\resources.assets'
OUT = os.path.join(DIST, 'ru_patch')


def sha256(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(8 << 20), b''):
            h.update(chunk)
    return h.hexdigest()


def main():
    os.makedirs(OUT, exist_ok=True)
    print('hashing original...')
    sha_o = sha256(ORIG)
    print('  ', sha_o)
    print('hashing patched...')
    sha_p = sha256(CUR)
    print('  ', sha_p)

    fo = open(ORIG, 'rb')
    mmo = mmap.mmap(fo.fileno(), 0, access=mmap.ACCESS_READ)
    fc = open(CUR, 'rb')
    mmc = mmap.mmap(fc.fileno(), 0, access=mmap.ACCESS_READ)

    spans = []
    for m in PATTERN.finditer(mmo):
        s = m.start()
        e = find_json_end(mmo, s)
        if e > s:
            spans.append((s, e))

    segments = []
    fwd = bytearray()
    rev = bytearray()
    for (s, e) in spans:
        a = bytes(mmo[s:e])
        b = bytes(mmc[s:e])
        if a == b:
            continue
        segments.append({
            'offset': s,
            'length': len(a),
            'part': len(fwd),
        })
        fwd += b
        rev += a

    mmo.close(); fo.close()
    mmc.close(); fc.close()

    print('segments:', len(segments), 'forward bytes: %.1f MB' % (len(fwd) / 1e6))

    data_dir = os.path.join(OUT, 'data')
    os.makedirs(data_dir, exist_ok=True)
    with open(os.path.join(data_dir, 'patch.bin'), 'wb') as f:
        f.write(bytes(fwd))
    with open(os.path.join(data_dir, 'undo.bin'), 'wb') as f:
        f.write(bytes(rev))

    manifest = {
        'app': 'AI Startup Simulator',
        'appid': '5178270',
        'buildid': '27343596',
        'file': 'AI Startup Simulator_Data\\resources.assets',
        'size': os.path.getsize(ORIG),
        'sha_original': sha_o,
        'sha_patched': sha_p,
        'segments': segments,
    }
    with open(os.path.join(data_dir, 'manifest.json'), 'w', encoding='utf-8') as f:
        json.dump(manifest, f, ensure_ascii=False, indent=1)
    print('manifest written')


if __name__ == '__main__':
    main()
