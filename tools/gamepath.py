"""Locate the AI Startup Simulator installation (demo or full)."""
import os, re, glob


def steam_libraries():
    libs = []
    candidates = [
        r'C:\Program Files (x86)\Steam',
        r'C:\Program Files\Steam',
        os.path.expandvars(r'%ProgramFiles(x86)%\Steam'),
    ]
    reg_paths = []
    try:
        import winreg
        for root in (winreg.HKEY_CURRENT_USER, winreg.HKEY_LOCAL_MACHINE):
            try:
                with winreg.OpenKey(root, r'Software\Valve\Steam') as k:
                    reg_paths.append(winreg.QueryValueEx(k, 'SteamPath')[0])
            except OSError:
                pass
    except Exception:
        pass

    for base in reg_paths + candidates:
        if base and os.path.isdir(base):
            vdf = os.path.join(base, 'steamapps', 'libraryfolders.vdf')
            if os.path.isfile(vdf):
                txt = open(vdf, encoding='utf-8', errors='replace').read()
                for m in re.finditer(r'"path"\s*"([^"]+)"', txt):
                    p = m.group(1).replace('\\\\', '\\')
                    if os.path.isdir(p):
                        libs.append(p)
            libs.append(base)
    seen = []
    for l in libs:
        if l not in seen:
            seen.append(l)
    return seen


def find_game(prefer_full=True):
    found = []
    for lib in steam_libraries():
        common = os.path.join(lib, 'steamapps', 'common')
        if not os.path.isdir(common):
            continue
        for d in os.listdir(common):
            if 'AI Startup Simulator' not in d:
                continue
            path = os.path.join(common, d)
            data_dirs = glob.glob(os.path.join(path, '*_Data'))
            for dd in data_dirs:
                if os.path.isfile(os.path.join(dd, 'data.unity3d')):
                    found.append((path, os.path.join(dd, 'data.unity3d')))
    if not found:
        return None
    if prefer_full:
        for path, bundle in found:
            if 'demo' not in path.lower():
                return path, bundle
    return found[0]


if __name__ == '__main__':
    res = find_game()
    if res:
        print('game:', res[0])
        print('bundle:', res[1], os.path.getsize(res[1]))
    else:
        print('game not found')
