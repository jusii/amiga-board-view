"""fetch_sources: a source already there is kept only at its pin, and then nothing is downloaded."""
import hashlib, io, os, subprocess, sys, zipfile, pytest
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'tools'))
import fetch_sources as F

def zipped(text):
    b = io.BytesIO()
    with zipfile.ZipFile(b, 'w') as z: z.writestr('a.txt', text)
    return b.getvalue()

def source(data): return {'name': 'z', 'url': 'https://example.invalid/z.zip', 'sha256': hashlib.sha256(data).hexdigest()}

@pytest.fixture
def root(tmp_path, monkeypatch):
    monkeypatch.setattr(F, 'R', str(tmp_path)); return tmp_path

def down(url): raise OSError('the site is down')

def test_a_zip_at_its_pin_needs_no_download(root, monkeypatch):
    data = zipped('one'); monkeypatch.setattr(F, 'download', lambda url: data); F.fetch(source(data))
    monkeypatch.setattr(F, 'download', down); F.fetch(source(data))
    assert (root / 'sources/z/a.txt').read_text() == 'one'

def test_a_zip_with_a_new_pin_is_fetched_again_and_kept_if_that_fails(root, monkeypatch):
    one, two = zipped('one'), zipped('two')
    monkeypatch.setattr(F, 'download', lambda url: one); F.fetch(source(one))
    monkeypatch.setattr(F, 'download', down)
    with pytest.raises(SystemExit): F.fetch(source(two))
    assert (root / 'sources/z/a.txt').read_text() == 'one'
    monkeypatch.setattr(F, 'download', lambda url: two); F.fetch(source(two))
    assert (root / 'sources/z/a.txt').read_text() == 'two'

def test_the_backup_copy_is_used_when_the_site_fails_and_only_at_the_pin(root, monkeypatch):
    one, two = zipped('one'), zipped('two')
    def site(copy, own=None):
        def get(url):
            if url.startswith(F.BACKUP): assert url == F.BACKUP + 'z.zip'; return copy
            if own is None: raise OSError('the site is down')
            return own
        monkeypatch.setattr(F, 'download', get)
    site(two)
    with pytest.raises(SystemExit): F.fetch(source(one))   # a copy that is not the pinned file
    assert not (root / 'sources/z').exists()
    site(one); F.fetch(source(one)); assert (root / 'sources/z/a.txt').read_text() == 'one'
    site(two, own=one); F.fetch(source(two)); assert (root / 'sources/z/a.txt').read_text() == 'two'   # the site has another file than the pin

def test_a_repository_moves_to_a_new_pin_but_never_over_local_edits(root):
    up = root / 'up'; up.mkdir()
    def g(*a): return subprocess.run(['git', '-C', str(up), '-c', 'user.name=t', '-c', 'user.email=t@users.noreply.github.com', *a], check=True, capture_output=True, text=True).stdout.strip()
    g('init', '-q'); g('config', 'uploadpack.allowAnySHA1InWant', 'true'); pins = []
    for t in ('one', 'two'): (up / 'a.txt').write_text(t); g('add', '.'); g('commit', '-qm', t); pins.append(g('rev-parse', 'HEAD'))
    at = lambda i: {'name': 'g', 'url': str(up), 'commit': pins[i]}
    f = root / 'sources/g/a.txt'
    F.fetch(at(0)); assert f.read_text() == 'one'
    F.fetch(at(1)); assert f.read_text() == 'two'
    f.write_text('mine')
    with pytest.raises(SystemExit): F.fetch(at(0))
    assert f.read_text() == 'mine'
