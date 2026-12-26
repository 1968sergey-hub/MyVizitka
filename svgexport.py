"""SVG with editable text, vector QR and embedded raster media."""
import base64, io, xml.etree.ElementTree as ET
from PIL import Image, ImageOps
from core import STYLES, objects, qr, text_geometry
NS='http://www.w3.org/2000/svg'; ET.register_namespace('',NS); ET.register_namespace('xlink','http://www.w3.org/1999/xlink')
def add(parent,tag,**attrs):return ET.SubElement(parent,'{'+NS+'}'+tag,{k.replace('_','-'):str(v) for k,v in attrs.items()})
def image(parent,im,x,y,w,h):
    b=io.BytesIO();im.save(b,format='PNG');el=add(parent,'image',x=x,y=y,width=w,height=h);el.set('{http://www.w3.org/1999/xlink}href','data:image/png;base64,'+base64.b64encode(b.getvalue()).decode())
def export_svg(path,c,wmm,hmm,back=False):
    side='back' if back else 'front'
    if side not in c.get('desktopLayout',{}):raise ValueError('Откройте конструктор и сохраните макет этой стороны (OK). / Save this side in Designer first.')
    w,h=round(wmm/25.4*300),round(hmm/25.4*300);bg,fg=STYLES[c.get('style',0)][1:]
    root=ET.Element('{'+NS+'}svg',{'width':f'{wmm}mm','height':f'{hmm}mm','viewBox':f'0 0 {w} {h}','version':'1.1'});add(root,'rect',width=w,height=h,fill=bg)
    if c.get('background'):
        with Image.open(c['background']) as im:image(root,ImageOps.fit(im.convert('RGBA'),(w,h)),0,0,w,h)
    defs=add(root,'defs')
    for i,o in enumerate(objects(c,back)):
        if not o.get('visible',True):continue
        x,y=round(o['x']*w),round(o['y']*h);ow,oh=max(1,round(o['w']*w)),max(1,round(o['h']*h));k=o['key'];clip=add(defs,'clipPath',id=f'clip{i}');add(clip,'rect',width=ow,height=oh);g=add(root,'g',transform=f'translate({x} {y})',clip_path=f'url(#clip{i})',opacity=1 if k=='qr' else o.get('opacity',100)/100)
        if k=='qr':
            mat=qr(c).get_matrix();n=len(mat);u=min(ow,oh)//n
            if not u:continue
            sz=u*n;xx=(ow-sz)//2;yy=(oh-sz)//2;add(g,'rect',x=xx,y=yy,width=sz,height=sz,fill='white');d=''.join(f'M{xx+a*u} {yy+b*u}h{u}v{u}h-{u}z' for b,row in enumerate(mat) for a,on in enumerate(row) if on);add(g,'path',d=d,fill='black')
        elif k in ('photo','logo'):
            if c.get(k):
                with Image.open(c[k]) as im:
                    im=ImageOps.contain(im.convert('RGBA'),(ow,oh));image(g,im,(ow-im.width)//2,(oh-im.height)//2,im.width,im.height)
        else:
            f,rows,color=text_geometry(c,o,ow,oh,fg);family,style=f.getname();asc,_=f.getmetrics()
            for line,xx,yy in rows:
                el=add(g,'text',x=xx,y=yy+asc,font_family=family,font_size=f.size,font_weight='bold' if 'bold' in style.lower() else 'normal',font_style='italic' if any(q in style.lower() for q in ('italic','oblique')) else 'normal',letter_spacing=o.get('tracking',0)*f.size/100,fill=color);el.set('{http://www.w3.org/XML/1998/namespace}space','preserve');el.text=line
    ET.ElementTree(root).write(path,encoding='utf-8',xml_declaration=True)
