"""Local vCard and template interchange; Android backup format 1."""
import copy, json, re, quopri
from pathlib import Path
from core import new_card, qr, validate_layout, write_backup

def unescape(s):
    return re.sub(r'\\([nN,;\\])',lambda m:'\n' if m[1].lower()=='n' else m[1],s)

def parts(s):
    # Split only unescaped semicolons, including empty components.
    out=['']; escaped=False
    for ch in s:
        if escaped:out[-1]+='\\'+ch; escaped=False
        elif ch=='\\':escaped=True
        elif ch==';':out.append('')
        else:out[-1]+=ch
    if escaped:out[-1]+='\\'
    return [unescape(x) for x in out]

def parse_vcards(text):
    text=text.lstrip('\ufeff').replace('\r\n','\n').replace('\r','\n')
    text=re.sub(r'\n[ \t]','',text)
    text=re.sub(r'(?im)(^.*ENCODING=QUOTED-PRINTABLE[^\n]*?)=\n',r'\1',text)
    result=[]
    for block in re.findall(r'(?ims)^BEGIN:VCARD\s*\n(.*?)^END:VCARD\s*$',text):
        c=new_card(); v=c['values']; fn=''; phones=[]; notes=[]
        for line in block.splitlines():
            if ':' not in line: continue
            head,val=line.split(':',1); key=head.split(';')[0].split('.')[-1].upper(); params=head.upper()
            if 'ENCODING=QUOTED-PRINTABLE' in params:
                charset=re.search(r'CHARSET=([^;:]+)',head,re.I); val=quopri.decodestring(val.encode('utf-8')).decode(charset[1] if charset else 'utf-8',errors='replace')
            if key=='N': v[:3]=(parts(val)+['']*3)[:3]
            elif key=='FN':fn=unescape(val)
            elif key=='ORG':v[3]=' / '.join(x for x in parts(val) if x)
            elif key=='TITLE':v[4]=unescape(val)
            elif key=='TEL':phones.append((params,unescape(val).removeprefix('tel:')))
            elif key in ('EMAIL','URL'):
                i=7 if key=='EMAIL' else 8
                if not v[i]:v[i]=unescape(val)
                else:notes.append(key+': '+unescape(val))
            elif key=='NOTE':
                for n in unescape(val).splitlines():
                    match=re.match(r'^(Telegram|VK|MAX):\s*(.*)$',n,re.I)
                    if match:v[{'telegram':9,'vk':10,'max':11}[match[1].lower()]]=match[2]
                    else:notes.append(n)
        if not any(v[:3]) and fn:v[1]=fn
        for param,number in phones:
            i=6 if 'WORK' in param and 'CELL' not in param else 5
            if not v[i]:v[i]=number
            elif not v[11-i]:v[11-i]=number
            else:notes.append('TEL: '+number)
        v[12]='\n'.join(notes); qr(c); result.append(c)
        if len(result)>1000:raise ValueError('Maximum 1000 contacts')
    if not result:raise ValueError('No valid vCard contacts found')
    return result

def load_vcf(path):
    p=Path(path)
    if p.stat().st_size>8*1024**2:raise ValueError('VCF > 8 MB')
    raw=p.read_bytes()
    try:text=raw.decode('utf-8-sig')
    except UnicodeDecodeError:text=raw.decode('cp1251')
    return parse_vcards(text)

def save_template(path,c):
    data={k:copy.deepcopy(c[k]) for k in ('style','desktopLayout','desktopWidth','desktopHeight') if k in c}
    # Custom text can contain private information: retain layout, omit text.
    for arr in data.get('desktopLayout',{}).values():
        for o in arr:
            if o['key']=='custom':o['text']=''
    Path(path).write_text(json.dumps({'format':'vizitka-template-1','design':data},ensure_ascii=False,indent=2),encoding='utf-8')

def load_template(path,c):
    p=Path(path)
    if p.stat().st_size>1024**2:raise ValueError('Template > 1 MB')
    d=json.loads(p.read_text(encoding='utf-8-sig'))
    if d.get('format')!='vizitka-template-1':raise ValueError('Invalid template')
    data=d['design']; candidate=copy.deepcopy(c)
    for k in ('style','desktopLayout','desktopWidth','desktopHeight'):
        candidate.pop(k,None)
        if k in data:candidate[k]=data[k]
    if not isinstance(candidate.get('style',0),int) or not 0<=candidate.get('style',0)<=3:raise ValueError('Invalid style')
    for k in ('desktopWidth','desktopHeight'):
        if k in candidate and (not isinstance(candidate[k],(int,float)) or not 30<=candidate[k]<=150):raise ValueError('Invalid size')
    validate_layout(candidate); return candidate

def android_export(path,cards,active,english):
    arr=copy.deepcopy(cards)
    for c in arr:
        for k in ('desktopLayout','desktopWidth','desktopHeight'):c.pop(k,None)
    write_backup(path,arr,active,english)
