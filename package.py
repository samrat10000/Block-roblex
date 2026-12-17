"""Rebuild the portable archive from this folder after checking exports."""
from pathlib import Path
import hashlib, json, zipfile
import check
from PIL import Image
root=Path('dist')
catalog=json.loads((root/'references.json').read_text('utf8'))
assert len(catalog)==11
for entry in catalog:
 image=root/entry['file']
 Image.open(image).verify()
 assert hashlib.sha256(image.read_bytes()).hexdigest()==entry['sha256']
 assert (root/(entry['model']+'.glb')).is_file()
with zipfile.ZipFile(root/'BlockKit.zip','w',zipfile.ZIP_DEFLATED) as kit:
 for p in sorted([*Path('.').glob('*.mjs'),*Path('.').glob('*.py'),*Path('.').glob('*.md'),*root.rglob('*')]):
  if p.is_file() and p.suffix!='.zip':kit.write(p)
with zipfile.ZipFile(root/'BlockKit.zip') as kit:
 assert kit.testzip() is None
 print('Verified',len(kit.namelist()),'files')

