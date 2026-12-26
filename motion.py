import math, subprocess
from PIL import Image, ImageDraw, ImageOps, ImageFilter, ImageChops
from core import render

def _soft_shine(card, t):
    cw, ch = card.size
    base = card.convert('RGBA')
    x = int((cw + ch * 1.2) * t - ch * 1.1)
    band = max(64, int(cw * 0.13))

    def mask_for(width, blur):
        m = Image.new('L', (cw, ch), 0)
        d = ImageDraw.Draw(m)
        d.polygon([(x, 0), (x + width, 0), (x - ch + width, ch), (x - ch, ch)], fill=255)
        return m.filter(ImageFilter.GaussianBlur(blur))

    halo_mask = mask_for(int(band * 2.2), max(18, cw // 38))
    core_mask = mask_for(band, max(8, cw // 80))
    tail_mask = mask_for(int(band * 1.35), max(12, cw // 55))

    def colorize(mask, rgb, alpha_scale):
        layer = Image.new('RGBA', (cw, ch), rgb + (0,))
        layer.putalpha(mask.point(lambda a: min(255, int(a * alpha_scale))))
        return layer

    overlay = Image.new('RGBA', (cw, ch), (0, 0, 0, 0))
    overlay = Image.alpha_composite(overlay, colorize(halo_mask, (255, 239, 196), 0.10))
    overlay = Image.alpha_composite(overlay, colorize(tail_mask, (255, 225, 160), 0.08))
    overlay = Image.alpha_composite(overlay, colorize(core_mask, (255, 248, 228), 0.22))
    return Image.alpha_composite(base, overlay).convert('RGB')

def frame(front,back,t,mode='flip',size=(1280,720)):
    w,h=size; out=Image.new('RGB',size,'#151b24'); scale=min(w*.85/front.width,h*.85/front.height); cw,ch=round(front.width*scale),round(front.height*scale)
    if mode=='flip':
        a=math.cos(2*math.pi*t); src=front if a>=0 else back; width=max(1,round(cw*abs(a))); card=src.resize((width,ch),Image.Resampling.LANCZOS)
    else:
        width=cw; card=front.resize((cw,ch),Image.Resampling.LANCZOS); card=_soft_shine(card,t)
    out.paste(card,((w-width)//2,(h-ch)//2)); return out

def export_mp4(path,front,back,mode,duration=6,fps=25):
    import imageio_ffmpeg
    from pathlib import Path
    p=Path(path); tmp=p.with_name(p.stem+'.partial.mp4'); count=round(duration*fps)
    cmd=[imageio_ffmpeg.get_ffmpeg_exe(),'-y','-loglevel','error','-f','rawvideo','-pix_fmt','rgb24','-s','1280x720','-r',str(fps),'-i','-','-an','-c:v','libx264','-pix_fmt','yuv420p','-movflags','+faststart',str(tmp)]
    try:
        with subprocess.Popen(cmd,stdin=subprocess.PIPE,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0)) as proc:
            for i in range(count): proc.stdin.write(frame(front,back,i/count,mode).tobytes())
            proc.stdin.close()
            if proc.wait()!=0: raise RuntimeError('FFmpeg export failed')
        tmp.replace(p)
    finally: tmp.unlink(missing_ok=True)
