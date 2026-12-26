import json, zipfile, re, copy, io, os, uuid
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageOps
import qrcode
from qrcode.image.svg import SvgPathImage
from reportlab.pdfgen import canvas
from reportlab.lib.utils import ImageReader
LABELS=['Фамилия','Имя','Отчество','Организация','Профессия / должность','Мобильный телефон','Рабочий телефон','Электронная почта','Сайт','Telegram','VK','MAX','Примечание']
EN=['Last name','First name','Middle name','Organization','Job title','Mobile phone','Work phone','Email','Website','Telegram','VK','MAX','Notes']
STYLES=[('Премиальный','#151b24','#d6b981'),('Минималистичный','#f3f2ed','#171717'),('Деловой','#123456','#ffffff'),('Творческий','#30213f','#efc4a2')]
MEDIA=('photo','logo','video','background')
ROOT=Path(os.environ.get('LOCALAPPDATA',str(Path.home())))/'MyVizitkaDesktop'; ROOT.mkdir(parents=True,exist_ok=True)
def new_card(): return dict(values=['']*13,include=[True]*13,style=0,backText='')
def vcard(c):
    v=[str(x).strip() if f else '' for x,f in zip(c['values'],c.get('include',[True]*13))]
    def esc(s): return s.replace('\\','\\\\').replace('\r\n','\n').replace('\r','\n').replace('\n','\\n').replace(';','\\;').replace(',','\\,')
    out=['BEGIN:VCARD','VERSION:3.0','N:'+';'.join(map(esc,v[:3]))+';;']
    for k,s in [('FN',' '.join(v[:3]).strip()),*zip(['ORG','TITLE','TEL;TYPE=CELL','TEL;TYPE=WORK','EMAIL;TYPE=INTERNET','URL'],v[3:9]),('NOTE','\n'.join([p+x for p,x in zip(['Telegram: ','VK: ','MAX: ',''],v[9:]) if x]))]:
        if s: out.append(k+':'+esc(s))
    return '\r\n'.join(out+['END:VCARD',''])
def qr(c):
    q=qrcode.QRCode(error_correction=qrcode.constants.ERROR_CORRECT_M,box_size=8,border=4); q.add_data(vcard(c)); q.make(fit=True); return q

def write_backup(path,cards,active=0,english=False):
    if not cards: raise ValueError('Нет визиток')
    arr=copy.deepcopy(cards); total=0
    temp=Path(str(path)+'.tmp')
    try:
        with zipfile.ZipFile(temp,'w',zipfile.ZIP_DEFLATED) as z:
            for i,c in enumerate(arr):
                for key in MEDIA:
                    if c.get(key):
                        p=Path(c[key]); size=p.stat().st_size; total+=size
                        if size>200*1024**2 or total>512*1024**2: raise ValueError('Архив слишком большой')
                        name=f'media/{i}-{key}'; z.write(p,name); c[key]=name
            z.writestr('cards.json',json.dumps(dict(format=1,cards=arr,active=active,english=english),ensure_ascii=False))
        os.replace(temp,path)
    finally: temp.unlink(missing_ok=True)
def read_backup(path):
    with zipfile.ZipFile(path) as z:
        infos=z.infolist(); names=[i.filename for i in infos]
        if len(names)!=len(set(names)) or len(names)>4001 or 'cards.json' not in names: raise ValueError('Некорректный архив')
        if any(not (n=='cards.json' or re.fullmatch(r'media/\d+-(photo|logo|video|background)',n)) for n in names): raise ValueError('Недопустимый файл')
        if z.getinfo('cards.json').file_size>8*1024**2 or sum(i.file_size for i in infos)>520*1024**2 or any(i.file_size>200*1024**2 for i in infos): raise ValueError('Архив слишком большой')
        m=json.loads(z.read('cards.json')); arr=m['cards']
        if m['format']!=1 or not isinstance(arr,list) or not 1<=len(arr)<=1000: raise ValueError('Неизвестный формат')
        for i,c in enumerate(arr):
            if len(c['values'])!=13 or not all(isinstance(v,str) for v in c['values']) or len(c.get('include',[True]*13))!=13: raise ValueError('Некорректные поля')
            qr(c)
            validate_layout(c)
            for key in MEDIA:
                if c.get(key) and (c[key]!=f'media/{i}-{key}' or c[key] not in names): raise ValueError('Отсутствует медиафайл')
        folder=ROOT/'media'/uuid.uuid4().hex; folder.mkdir(parents=True)
        for i,c in enumerate(arr):
            for key in MEDIA:
                if c.get(key):
                    p=folder/f'{i}-{key}'; p.write_bytes(z.read(c[key])); c[key]=str(p)
        return arr,max(0,min(len(arr)-1,int(m.get('active',0)))),bool(m.get('english',False))
def font(size,bold=False):
    candidates=[Path(os.environ.get('WINDIR','C:/Windows'))/'Fonts'/('arialbd.ttf' if bold else 'arial.ttf'),Path('/usr/share/fonts/truetype/dejavu')/('DejaVuSans-Bold.ttf' if bold else 'DejaVuSans.ttf')]
    for p in candidates:
        if p.exists(): return ImageFont.truetype(str(p),max(10,int(size)))
    return ImageFont.truetype('DejaVuSans.ttf',max(10,int(size)))
def render(c,wmm=90,hmm=50,back=False):
    w,h=round(wmm/25.4*300),round(hmm/25.4*300); s=min(w/1063,h/591); bg,fg=STYLES[max(0,min(3,int(c.get('style',0))))][1:]; im=Image.new('RGB',(w,h),bg)
    if c.get('background'):
        with Image.open(c['background']) as src: im=ImageOps.fit(src.convert('RGB'),(w,h))
    d=ImageDraw.Draw(im); pad=int(35*s); v=c['values']; flags=c.get('include',[True]*13)
    def text(x,y,t,maxw,size,bold=False):
        f=font(size*s,bold)
        while d.textlength(t,font=f)>maxw and f.size>10: f=font(f.size-1,bold)
        while t and d.textlength(t,font=f)>maxw: t=t[:-1]
        d.text((x,y),t,font=f,fill=fg)
    if back:
        lines=[v[i] for i in range(3,13) if flags[i] and v[i]]+str(c.get('backText','')).splitlines(); step=max(1,(h-2*pad)//max(2,len(lines)+1)); text(pad,pad,'Контакты / Contacts',w-2*pad,min(45,step/s*.85),True)
        for i,t in enumerate(lines): text(pad,pad+(i+1)*step,t,w-2*pad,min(32,step/s*.8))
    else:
        matrix=qr(c).get_matrix(); n=len(matrix); side=int(min(h-2*pad,w*.43)); unit=side//n
        if unit<1: raise ValueError('QR слишком велик для макета')
        side=unit*n; x=w-pad-side; y=(h-side)//2; d.rectangle((x,y,x+side-1,y+side-1),fill='white')
        for j,row in enumerate(matrix):
            for i,b in enumerate(row):
                if b: d.rectangle((x+i*unit,y+j*unit,x+(i+1)*unit-1,y+(j+1)*unit-1),fill='black')
        maxw=x-2*pad; top=pad
        for key in ('photo','logo'):
            if c.get(key):
                with Image.open(c[key]) as src:
                    img=ImageOps.contain(src.convert('RGBA'),(maxw,int(h*.19))); im.paste(img,(pad,top),img); top+=img.height+int(10*s)
        lines=[(' '.join(v[:2]),44,True),(v[2],32,True),(v[4],32,False),(v[3],28,False)]
        for t,size,b in lines:
            if t: text(pad,top,t,maxw,size,b); top+=int(size*s*1.25)
    return im

def export_pdf(path,c,w,h):
    pt=72/25.4; pdf=canvas.Canvas(str(path),pagesize=(w*pt,h*pt))
    for back in (False,True): pdf.drawImage(ImageReader(render(c,w,h,back)),0,0,width=w*pt,height=h*pt); pdf.showPage()
    pdf.save()

# Desktop-only composition, stored in the existing backup as an optional field.
legacy_render=render
def default_layout(back=False):
    if back:return [dict(key='contacts',x=.05,y=.06,w=.90,h=.65),dict(key='backText',x=.05,y=.73,w=.90,h=.22)]
    return [dict(key='photo',x=.05,y=.06,w=.19,h=.32),dict(key='logo',x=.29,y=.06,w=.22,h=.25),dict(key='name',x=.05,y=.40,w=.53,h=.12),dict(key='job',x=.05,y=.53,w=.53,h=.09),dict(key='org',x=.05,y=.63,w=.53,h=.08),dict(key='contacts',x=.05,y=.73,w=.53,h=.23),dict(key='qr',x=.61,y=.12,w=.35,h=.76)]
def objects(c,back=False):
    return copy.deepcopy(c.get('desktopLayout',{}).get('back' if back else 'front',default_layout(back)))
def object_image(c,o,w,h,fg):
    k=o['key']; v=c['values']; out=Image.new('RGBA',(w,h)); d=ImageDraw.Draw(out)
    if k=='qr':
        matrix=qr(c).get_matrix(); n=len(matrix); unit=min(w,h)//n
        if unit<1:return out
        side=n*unit; x=(w-side)//2;y=(h-side)//2;d.rectangle((x,y,x+side-1,y+side-1),fill='white')
        for j,row in enumerate(matrix):
            for i,b in enumerate(row):
                if b:d.rectangle((x+i*unit,y+j*unit,x+(i+1)*unit-1,y+(j+1)*unit-1),fill='black')
        return out
    if k in ('photo','logo'):
        if c.get(k):
            with Image.open(c[k]) as src: im=ImageOps.contain(src.convert('RGBA'),(w,h));out.alpha_composite(im,((w-im.width)//2,(h-im.height)//2))
        if o.get('opacity',100)!=100:out.putalpha(out.getchannel('A').point(lambda a:int(a*o.get('opacity',100)/100)))
        return out
    f, rows, color = text_geometry(c,o,w,h,fg)
    for line,x,y in rows:
        draw_spaced(d,line,x,y,f,o.get('tracking',0),color)
    if o.get('opacity',100)!=100:out.putalpha(out.getchannel('A').point(lambda a:int(a*o.get('opacity',100)/100)))
    return out

def draw_spaced(d,line,x,y,f,tracking,color):
    if not tracking:d.text((x,y),line,font=f,fill=color);return
    for i,ch in enumerate(line):
        d.text((x+d.textlength(line[:i],font=f)+i*tracking*f.size/100,y),ch,font=f,fill=color)

def text_geometry(c,o,w,h,fg):
    k=o['key'];v=c['values'];d=ImageDraw.Draw(Image.new('L',(1,1)))
    t={'name':' '.join(v[:3]).strip(),'job':v[4],'org':v[3],'contacts':'\n'.join(v[i] for i in range(5,13) if v[i] and i in o.get('fields',list(range(5,13)))),'backText':c.get('backText',''),'custom':o.get('text','')}.get(k,'')
    lines=t.splitlines(); size=max(10,int(o.get('size',36)*w/max(1,o['w']*1063))); size=min(size,max(10,h//max(1,len(lines))))
    def chosen(n):
        name=o.get('fontFile','')
        if name and Path(name).name==name and re.fullmatch(r'[^/\\:]+\.(ttf|otf|ttc)',name,re.I):
            try:
                from fontsource import resolve_font, open_font
                path=resolve_font(name)
                if path:return open_font(path,o.get('fontIndex',0),n)
            except (OSError,ValueError):pass
        return font(n,k=='name')
    f=chosen(size); color=o.get('color') or fg
    tracking=o.get('tracking',0); leading=o.get('leading',120)/100
    def length(line):return max(0,d.textlength(line,font=f)+max(0,len(line)-1)*tracking*f.size/100)
    while f.size>10 and (any(length(l)>w for l in lines) or len(lines)*int(f.size*leading)>h):f=chosen(f.size-1)
    rows=[]
    for i,line in enumerate(lines):
        x={'center':(w-length(line))/2,'right':w-length(line)}.get(o.get('align','left'),0)
        rows.append((line,max(0,x),int(i*f.size*leading)))
    return f,rows,color

def render(c,wmm=90,hmm=50,back=False):
    side='back' if back else 'front'
    if side not in c.get('desktopLayout',{}):return legacy_render(c,wmm,hmm,back)
    w,h=round(wmm/25.4*300),round(hmm/25.4*300);bg,fg=STYLES[max(0,min(3,int(c.get('style',0))))][1:]; im=Image.new('RGBA',(w,h),bg)
    if c.get('background'):
        with Image.open(c['background']) as src:im=ImageOps.fit(src.convert('RGBA'),(w,h))
    for o in objects(c,back):
        if not o.get('visible',True):continue
        x,y=round(o['x']*w),round(o['y']*h);ow,oh=max(1,round(o['w']*w)),max(1,round(o['h']*h)); layer=object_image(c,o,ow,oh,fg);im.alpha_composite(layer,(x,y))
    return im.convert('RGB')


def validate_layout(c):
    layouts=c.get('desktopLayout',{})
    if not isinstance(layouts,dict):raise ValueError('Некорректный макет')
    for side,arr in layouts.items():
        if side not in ('front','back') or not isinstance(arr,list) or not 1<=len(arr)<=40:raise ValueError('Некорректный макет')
        for o in arr:
            if not isinstance(o,dict) or o.get('key') not in ('photo','logo','name','job','org','contacts','qr','backText','custom'):raise ValueError('Неизвестный объект')
            for k in ('x','y','w','h'):
                if not isinstance(o.get(k),(float,int)) or not 0<=o[k]<=1 or (k in ('w','h') and o[k]<.04):raise ValueError('Некорректный размер объекта')
            if o['x']+o['w']>1.00001 or o['y']+o['h']>1.00001:raise ValueError('Объект вне макета')
            if not 0<=o.get('opacity',100)<=100 or not 10<=o.get('size',36)<=200:raise ValueError('Некорректные свойства объекта')
            if 'text' in o and (not isinstance(o['text'],str) or len(o['text'])>2000):raise ValueError('Некорректный текст')
            if 'fontFile' in o and (not isinstance(o['fontFile'],str) or not re.fullmatch(r'[^/\\:]+\.(ttf|otf|ttc)',o['fontFile'],re.I)):raise ValueError('Некорректный шрифт')
            if 'fontIndex' in o and (type(o['fontIndex']) is not int or not 0<=o['fontIndex']<64):raise ValueError('Некорректное начертание')
            if 'color' in o and not re.fullmatch(r'#[0-9a-fA-F]{6}',o['color']):raise ValueError('Некорректный цвет')

            if o.get('align','left') not in ('left','center','right'):raise ValueError('Invalid alignment')
            for key,lo,hi,default in [('tracking',-10,50,0),('leading',70,250,120)]:
                val=o.get(key,default)
                if not isinstance(val,(int,float)) or not lo<=val<=hi:raise ValueError('Invalid typography')
