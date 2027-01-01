"""Fetch every board's sources into sources/<name>: a git repository at the exact commit its manifest pins, or a zip file
checked against its sha256 and unpacked (zips inside it are unpacked into a folder of the same name).
Usage: fetch_sources.py [--private]   (--private also fetches sources of private boards)"""
import hashlib, io, os, shutil, subprocess, sys, urllib.request, zipfile
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, R + '/tools')
from manifest import load_boards, ManifestError

def git(d, *a):
    subprocess.run(['git', '-C', d, *a], check=True, capture_output=True, text=True)

# Copies of zips whose own site is often down, with their author's credit and terms: a release of this project on GitHub.
BACKUP = 'https://github.com/stefanskotte/amiga-board-view/releases/download/source-backup/'

def download(url):
    with urllib.request.urlopen(url, timeout=60) as r: return r.read()

def pinned(s):
    """The zip with the SHA-256 the manifest pins: from its own site, or the backup copy when that fails."""
    why = []
    for url in (s['url'], BACKUP + s['url'].rsplit('/', 1)[1]):
        try: data = download(url)
        except OSError as e: why.append(f'{url}: {e}'); continue
        got = hashlib.sha256(data).hexdigest()
        if got == s['sha256']: return data
        why.append(f'{url} has sha256 {got}, the manifest pins {s["sha256"]}')
    sys.exit(f'{s["name"]}: ' + '; '.join(why))

def unpack(data, d):
    """Unpack a zip into d, and every zip inside it into a folder named after it. Nothing may land outside d."""
    root = os.path.realpath(d)
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        for info in z.infolist():
            if info.is_dir(): continue
            out = os.path.realpath(os.path.join(d, info.filename))
            if not out.startswith(root + os.sep): raise ValueError(f'{info.filename} would be written outside the source folder')
            body = z.read(info)
            if info.filename.lower().endswith('.zip'): unpack(body, out[:-4])
            else:
                os.makedirs(os.path.dirname(out), exist_ok=True)
                with open(out, 'wb') as f: f.write(body)

def _head(d):
    r = subprocess.run(['git', '-C', d, 'rev-parse', '--show-toplevel', 'HEAD'], capture_output=True, text=True).stdout.split('\n')
    return r[1] if len(r) > 1 and os.path.realpath(r[0]) == os.path.realpath(d) else None   # not the HEAD of a repository around it

def fetch(s):
    """Fetch one source unless it is there at its pin. CI starts from the last cache, which may hold an older pin."""
    d = os.path.join(R, 'sources', s['name'])
    pin = os.path.join(R, 'sources', '.pins', s['name'])   # the SHA-256 of the zip a folder was unpacked from
    if os.path.exists(d):
        if 'sha256' in s: old = open(pin).read().strip() if os.path.exists(pin) else s['sha256']   # fetched before pins were noted: taken as it is
        else: old = _head(d)
        if old == s.get('sha256', s.get('commit')): print(s['name'], 'already present'); return
        if 'sha256' not in s:
            try: git(d, 'fetch', '-q', '--depth', '1', s['url'], s['commit']); git(d, 'checkout', '-q', 'FETCH_HEAD')   # stops, and changes nothing, on local edits
            except subprocess.CalledProcessError as e: sys.exit(f'{s["name"]} is at {old}, not at its pin {s["commit"]}, and could not be moved there: {(e.stderr or "").strip()}')
            print(s['name'], 'moved to its new pin'); return
    if 'sha256' in s:
        data = pinned(s)
        part = d + '.part'   # unpacked beside it and renamed when whole, so a stopped unpack never looks fetched
        shutil.rmtree(part, ignore_errors=True)
        try: unpack(data, part)
        except (ValueError, zipfile.BadZipFile) as e: shutil.rmtree(part, ignore_errors=True); sys.exit(f'{s["name"]}: {e}')
        except BaseException: shutil.rmtree(part, ignore_errors=True); raise
        shutil.rmtree(d, ignore_errors=True); os.replace(part, d)
        os.makedirs(os.path.dirname(pin), exist_ok=True)
        with open(pin, 'w') as f: f.write(s['sha256'])
        print(s['name'], 'fetched'); return
    try:
        os.makedirs(d); git(d, 'init', '-q'); git(d, 'remote', 'add', 'origin', s['url'])
        git(d, 'fetch', '-q', '--depth', '1', 'origin', s['commit']); git(d, 'checkout', '-q', 'FETCH_HEAD')
    except subprocess.CalledProcessError as e:
        subprocess.run(['rm', '-rf', d])
        sys.exit(f'could not fetch {s["name"]} from {s["url"]} at {s["commit"]}: {(e.stderr or "").strip()}')
    print(s['name'], 'fetched')

if __name__ == '__main__':
    try: boards = load_boards(R, include_private='--private' in sys.argv)
    except ManifestError as e: sys.exit(str(e))
    seen = set()
    for b in boards:
        for s in b['sources']:
            if s['name'] not in seen: seen.add(s['name']); fetch(s)
