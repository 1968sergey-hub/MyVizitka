from pathlib import Path
import shutil, hashlib
base=Path(__file__).resolve().parent
folder=base/'dist'/'MyVizitka'
assert (folder/'MyVizitka.exe').is_file(), 'EXE missing'
release=base/'release';release.mkdir(exist_ok=True)
p=Path(shutil.make_archive(str(release/'MyVizitka_1.0_Portable_x64'),'zip',root_dir=folder.parent,base_dir=folder.name))
with p.open('rb') as f: digest=hashlib.file_digest(f,'sha256').hexdigest()
p.with_suffix('.zip.sha256').write_text(digest+'  '+p.name+'\n',encoding='ascii')
print(p)
