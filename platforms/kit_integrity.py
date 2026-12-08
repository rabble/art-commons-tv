"""Validate the hosted directory and its complete download as one release."""
import hashlib
import json
from pathlib import Path
import sys
from zipfile import ZipFile

ARCHIVE = 'Art-Commons-TV-Test-Kit.zip'
DOWNLOAD = '<a class="text-link" href="' + ARCHIVE + '" download>Download the complete test kit <span aria-hidden="true">↓</span></a>'


def digest(path):
    with path.open('rb') as stream: return hashlib.file_digest(stream, 'sha256').hexdigest()


def validate(folder):
    folder = Path(folder).resolve()
    release = json.loads((folder / 'release.json').read_text())
    if release['archive'] != ARCHIVE or release['sha256'] != digest(folder / ARCHIVE) or release['bytes'] != (folder / ARCHIVE).stat().st_size:
        raise ValueError('Complete-kit archive does not match release metadata')
    manifest = json.loads((folder / 'build-manifest.json').read_text())
    for artifact in manifest['artifacts']:
        path = (folder / artifact['file']).resolve()
        if not path.is_relative_to(folder) or not path.is_file(): raise ValueError('Missing/unsafe artifact')
        if path.stat().st_size != artifact['bytes'] or digest(path) != artifact['sha256']:
            raise ValueError('Artifact checksum mismatch: ' + artifact['file'])
    with ZipFile(folder / ARCHIVE) as archive:
        prefix = 'Art-Commons-TV-Test-Kit/'
        files = {str(path.relative_to(folder)): path for path in folder.rglob('*') if path.is_file() and path.name not in {ARCHIVE, 'release.json'}}
        names = {name[len(prefix):] for name in archive.namelist() if name.startswith(prefix) and not name.endswith('/')}
        if names != set(files): raise ValueError('Hosted kit and complete archive file inventories differ')
        for name, path in files.items():
            if path.is_symlink(): raise ValueError('Symlinks are not allowed')
            data = archive.read(prefix + name)
            if name == 'index.html':
                if data.decode().replace('<!-- KIT_DOWNLOAD -->', DOWNLOAD) != path.read_text():
                    raise ValueError('Hosted/downloaded kit indexes differ')
            elif hashlib.sha256(data).hexdigest() != digest(path):
                raise ValueError('Hosted/archive content mismatch: ' + name)
    return manifest


if __name__ == '__main__':
    value = validate(sys.argv[1])
    print('Validated', len(value['artifacts']), 'artifacts and complete-kit contents')
