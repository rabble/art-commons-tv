"""Bind the actual native output bytes to the Git state used to build them."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys

root = Path(__file__).resolve().parents[1]
revision = subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=root, text=True).strip()
dirty = bool(subprocess.check_output(['git', 'status', '--porcelain'], cwd=root, text=True).strip())
for argument in sys.argv[1:]:
    artifact = Path(argument)
    with artifact.open('rb') as stream: checksum = hashlib.file_digest(stream, 'sha256').hexdigest()
    record = {'base_revision': revision, 'source_dirty': dirty, 'source_revision': None if dirty else revision, 'sha256': checksum}
    artifact.with_name(artifact.name + '.provenance.json').write_text(json.dumps(record, indent=2) + '\n')
