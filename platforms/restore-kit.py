"""Preserve the existing published kit during a website-only deploy from a fresh checkout."""
import hashlib
import json
from pathlib import Path
import shutil
import stat
import subprocess
import sys
import tempfile
from zipfile import ZipFile

ORIGIN = 'https://artcommonstv.rabblelabs.com/test-kit/'
ARCHIVE = 'Art-Commons-TV-Test-Kit.zip'
output = Path(sys.argv[1]).resolve()
with tempfile.TemporaryDirectory() as temporary:
    folder = Path(temporary)
    for name in ['release.json', ARCHIVE]:
        subprocess.run(['curl', '--fail', '--silent', '--show-error', '--location', '--max-time', '120', '--output', str(folder / name), ORIGIN + name], check=True)
    release = json.loads((folder / 'release.json').read_text())
    with (folder / ARCHIVE).open('rb') as stream:
        if hashlib.file_digest(stream, 'sha256').hexdigest() != release['sha256']:
            raise ValueError('Published kit checksum mismatch')
    with ZipFile(folder / ARCHIVE) as archive:
        for item in archive.infolist():
            path = Path(item.filename)
            if path.is_absolute() or '..' in path.parts or not path.parts or path.parts[0] != 'Art-Commons-TV-Test-Kit':
                raise ValueError('Unsafe test-kit archive path')
            if stat.S_ISLNK(item.external_attr >> 16):
                raise ValueError('Symlinks are not allowed in test kits')
        archive.extractall(folder / 'extracted')
    source = folder / 'extracted/Art-Commons-TV-Test-Kit'
    shutil.copytree(source, output, dirs_exist_ok=True)
    for name in ['release.json', ARCHIVE]: shutil.copy2(folder / name, output / name)
    page = output / 'index.html'
    button = '<a class="text-link" href="' + ARCHIVE + '" download>Download the complete test kit <span aria-hidden="true">↓</span></a>'
    page.write_text(page.read_text().replace('<!-- KIT_DOWNLOAD -->', button))
print('Restored the last published test kit; native SDKs are not required for website-only deployment.')
