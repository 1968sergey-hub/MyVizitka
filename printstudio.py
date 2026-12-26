"""Print imposition in millimetres. No changes to the card library."""
from dataclasses import dataclass
from math import floor
from PIL import Image, ImageOps
from core import render, canvas, ImageReader, io

@dataclass(frozen=True)
class Sheet:
    pw: float=210; ph: float=297; w: float=90; h: float=50
    margin: float=8; gap: float=6; bleed: float=2; safe: float=3
    marks: bool=True; duplex: str='long'; count: int=0; mono: bool=False
    dx: float=0; dy: float=0
    def positions(self,back=False):
        if min(self.pw,self.ph,self.w,self.h)<=0 or min(self.margin,self.gap,self.bleed,self.safe)<0: raise ValueError('Invalid dimensions')
        if self.gap<2*self.bleed: raise ValueError('Gap must be at least twice the bleed / Интервал должен быть не меньше двух вылетов')
        if self.safe*2>=min(self.w,self.h): raise ValueError('Safe zone too large / Безопасная зона слишком велика')
        edge=max(self.margin,self.bleed+(3 if self.marks else 0))
        nx=floor((self.pw-2*edge+self.gap+1e-8)/(self.w+self.gap)); ny=floor((self.ph-2*edge+self.gap+1e-8)/(self.h+self.gap))
        if min(nx,ny)<1:raise ValueError('Card does not fit / Визитка не помещается')
        ox=(self.pw-nx*self.w-(nx-1)*self.gap)/2; oy=(self.ph-ny*self.h-(ny-1)*self.gap)/2
        pos=[(ox+i*(self.w+self.gap),oy+j*(self.h+self.gap)) for j in range(ny) for i in range(nx)]
        if self.count:pos=pos[:self.count]
        if back and self.duplex!='none':
            mirror_x=(self.ph>=self.pw)==(self.duplex=='long')
            pos=[((self.pw-self.w-x if mirror_x else x)+self.dx,(y if mirror_x else self.ph-self.h-y)+self.dy) for x,y in pos]
        if any(x-self.bleed<0 or y-self.bleed<0 or x+self.w+self.bleed>self.pw+1e-7 or y+self.h+self.bleed>self.ph+1e-7 for x,y in pos):raise ValueError('Back offset outside page / Оборот выходит за лист')
        return pos

def bleed_image(im,b):
    if not b:return im
    w,h=im.size; out=Image.new('RGB',(w+2*b,h+2*b));out.paste(im,(b,b))
    out.paste(im.crop((0,0,w,1)).resize((w,b)),(b,0));out.paste(im.crop((0,h-1,w,h)).resize((w,b)),(b,b+h))
    out.paste(out.crop((b,0,b+1,h+2*b)).resize((b,h+2*b)),(0,0));out.paste(out.crop((b+w-1,0,b+w,h+2*b)).resize((b,h+2*b)),(b+w,0));return out

def mark_lines(s,x,y):
    # Marks outside the bleed; shorten inside tight gaps to avoid neighbouring artwork.
    start=s.bleed+.3; end=min(s.bleed+3,s.gap-s.bleed-.2)
    if end<=start:return []
    return [(xx,yy+sign*start,xx,yy+sign*end) for xx in (x,x+s.w) for yy,sign in ((y,-1),(y+s.h,1))]+[(xx+sign*start,yy,xx+sign*end,yy) for yy in (y,y+s.h) for xx,sign in ((x,-1),(x+s.w,1))]

def artwork(c,s,back):
    im=render(c,s.w,s.h,back)
    if s.mono:im=ImageOps.grayscale(im).point(lambda x:255 if x>=128 else 0).convert('RGB')
    return bleed_image(im,round(s.bleed*300/25.4))

def sheet_image(c,s,back=False,dpi=300,guides=False):
    from PIL import ImageDraw
    k=dpi/25.4; out=Image.new('RGB',(round(s.pw*k),round(s.ph*k)),'white'); d=ImageDraw.Draw(out); art=artwork(c,s,back)
    for x,y in s.positions(back):
        left,top=round((x-s.bleed)*k),round((y-s.bleed)*k);right,bottom=round((x+s.w+s.bleed)*k),round((y+s.h+s.bleed)*k)
        out.paste(art.resize((right-left,bottom-top),Image.Resampling.LANCZOS),(left,top))
        if s.marks:
            for a,b,e,f in mark_lines(s,x,y):d.line((a*k,b*k,e*k,f*k),fill='black',width=max(1,round(.15*k)))
        if guides:
            for inset,col in [(0,'#e07928'),(s.safe,'#26a578')]:d.rectangle(((x+inset)*k,(y+inset)*k,(x+s.w-inset)*k,(y+s.h-inset)*k),outline=col,width=1)
    return out

def sheet_pdf(path,c,s):
    k=72/25.4; p=canvas.Canvas(str(path),pagesize=(s.pw*k,s.ph*k))
    for back in ([False] if s.duplex=='none' else [False,True]):
        art=ImageReader(artwork(c,s,back));p.setLineWidth(.15*k)
        for x,y in s.positions(back):
            p.drawImage(art,(x-s.bleed)*k,(s.ph-y-s.h-s.bleed)*k,(s.w+2*s.bleed)*k,(s.h+2*s.bleed)*k)
            if s.marks:
                for a,b,e,f in mark_lines(s,x,y):p.line(a*k,(s.ph-b)*k,e*k,(s.ph-f)*k)
        p.showPage()
    p.save()
