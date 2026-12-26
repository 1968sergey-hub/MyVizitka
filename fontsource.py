from pathlib import Path
import os
from PIL import ImageFont

def font_folders():
    if os.name=='nt':
        return [Path(os.environ.get('WINDIR','C:/Windows'))/'Fonts',Path(os.environ.get('LOCALAPPDATA',str(Path.home())))/'Microsoft'/'Windows'/'Fonts']
    return [Path('/usr/share/fonts/truetype/dejavu')]

def resolve_font(name):
    if not name or Path(name).name!=name or any(c in name for c in '/\\:'):return None
    for folder in font_folders():
        p=folder/name
        if p.is_file():return p
    return None

def open_font(path,index,size):return ImageFont.truetype(str(path),max(10,int(size)),index=int(index))

def font_entries():
    result=[]; seen=set()
    for folder in font_folders():
        if not folder.is_dir():continue
        for path in sorted(folder.iterdir()):
            if path.suffix.lower() not in ('.ttf','.otf','.ttc') or path.name.casefold() in seen:continue
            seen.add(path.name.casefold())
            for i in range(64 if path.suffix.lower()=='.ttc' else 1):
                try:family,style=open_font(path,i,22).getname()
                except (OSError,ValueError):break
                result.append((str(path),i,family,style))
    return result
