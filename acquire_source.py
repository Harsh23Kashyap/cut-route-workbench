"""Acquire the author-linked archive and verify the selected method source."""

import hashlib
import json
from pathlib import Path
import urllib.request
import zipfile

ROOT = Path(__file__).resolve().parent
MD5 = 'f7d1a7230b9a178ce4e735d715a06967'
SHA = 'cb52f4cfe9f429c1418f26b73b327c89fabb28eb6f355a8598f1f729042f7eaa'
MEMBER = 'fpqa-revision-AE/compilers/FPQAC/fpqac_generic_compiler.py'


def fetch(url):
    request = urllib.request.Request(url, headers={'User-Agent': 'CutRouteReproduction/1.0'})
    with urllib.request.urlopen(request, timeout=120) as response:
        return response.read()


def main():
    sources = ROOT / 'sources'
    sources.mkdir(exist_ok=True)
    archive = sources / 'atomique-artifact.zip'
    if not archive.exists():
        metadata = json.loads(fetch('https://zenodo.org/api/records/10995324'))
        file = next(f for f in metadata['files'] if f['key'] == 'fpqa-revision-AE.zip')
        assert file['checksum'] == 'md5:' + MD5
        body = fetch(file['links']['self'])
        assert hashlib.md5(body).hexdigest() == MD5
        archive.write_bytes(body)
    assert hashlib.md5(archive.read_bytes()).hexdigest() == MD5
    with zipfile.ZipFile(archive) as z:
        body = z.read(MEMBER)
    assert hashlib.sha256(body).hexdigest() == SHA
    target = sources / 'code/compilers/FPQAC/fpqac_generic_compiler.py'
    target.parent.mkdir(parents=True, exist_ok=True)
    if target.exists():
        assert target.read_bytes() == body
    else:
        target.write_bytes(body)
    print('Verified author archive and unchanged selected method source; no compiler executed.')


if __name__ == '__main__':
    main()
