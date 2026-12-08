"""Draw the fixed role badges and encode multi-resolution Windows CUR frames."""
import math
import os
from pathlib import Path
import struct

from PIL import Image, ImageDraw, ImageFont

SIZES = (32, 48, 64, 128, 256)
INK, CREAM, GOLD, RED, JADE = '#382527', '#fff3d6', '#ffc34a', '#e64532', '#2f9b93'
# Filename, Chinese caption, hotspot on the 64-unit badge design grid.
STATES = [
    ('normal_select','正常选择',(3,3)),
    ('help_select','帮助选择',(3,3)),
    ('working_in_background','后台运行',(3,3)),
    ('busy','忙碌',(23,30)),
    ('precision_select','精确选择',(24,26)),
    ('text_select','文本选择',(18,31)),
    ('handwriting','手写',(4,56)),
    ('unavailable','不可用',(22,28)),
    ('vertical_resize','垂直调整',(21,31)),
    ('horizontal_resize','水平调整',(31,43)),
    ('diagonal_resize_nwse','西北–东南调整',(31,31)),
    ('diagonal_resize_nesw','东北–西南调整',(31,31)),
    ('move','移动',(27,28)),
    ('alternate_select','候选选择',(20,4)),
    ('link_select','链接选择',(13,6)),
    ('location_select','位置选择',(19,52)),
    ('person_select','个人选择',(13,6)),
]

def load_font(filename, size, override):
    """Load a user-supplied font file or the original Windows face."""
    configured = os.environ.get(override)
    windir = os.environ.get('WINDIR')
    path = Path(configured) if configured else None
    if path is None and windir:
        path = Path(windir) / 'Fonts' / filename
    if path is None or not path.is_file():
        raise OSError(f'Font file not found: {path or filename}. Set {override} to a font file.')
    try:
        return ImageFont.truetype(str(path), size)
    except OSError as exc:
        raise OSError(f'Cannot read {path}; check {override}.') from exc


def render(state):
    name = state[0]
    k=8
    im=Image.new('RGBA',(64*k,64*k))
    d=ImageDraw.Draw(im)
    def points(p): return [(round(x*k),round(y*k)) for x,y in p]
    def polygon(p,fill):
        q=points(p);d.line(q+[q[0]],fill=CREAM,width=5*k,joint='curve')
        d.polygon(q,fill=fill);d.line(q+[q[0]],fill=INK,width=2*k,joint='curve')
    def stroke(p,fill,width):
        q=points(p)
        for color,n in [(CREAM,width+4),(INK,width+2),(fill,width)]:
            d.line(q,fill=color,width=round(n*k),joint='curve')
    def disk(cx,cy,rad,fill):
        for a,c in [(rad+1,CREAM),(rad,INK),(rad-1.7,fill)]:
            d.ellipse(((cx-a)*k,(cy-a)*k,(cx+a)*k,(cy+a)*k),fill=c)
    def wheel(cx,cy,r):
        for rr,c,ww in [(r+2,CREAM,8),(r+1,INK,6),(r-0.5,GOLD,3.5)]:
            d.ellipse(((cx-rr)*k,(cy-rr)*k,(cx+rr)*k,(cy+rr)*k),outline=c,width=int(ww*k))
    def arrow(cx,cy,deg,length,twoway=True):
        half=length/2
        p=[(half,0),(half-9,-6.5),(half-9,-2.4),(-half+9,-2.4)]
        p+=([(-half+9,-6.5),(-half,0),(-half+9,6.5)] if twoway else [(-half,-2.4),(-half,2.4)])
        p += [(-half+9,2.4),(half-9,2.4),(half-9,6.5)]
        a=math.radians(deg); polygon([(cx+x*math.cos(a)-y*math.sin(a),cy+x*math.sin(a)+y*math.cos(a)) for x,y in p],GOLD)
    if name in ('normal_select','help_select','working_in_background'):
        polygon([(3,3),(31,25),(20,26),(25,39),(19,42),(13,28),(6,34)],GOLD)
        d.polygon(points([(6,8),(24,23),(16,23)]), fill='#ffeb9a')
        if name=='help_select':
            disk(18,49,10,JADE)
            f=load_font('arialbd.ttf', int(17*k), 'CURSOR_FONT_BOLD')
            d.text((18*k,49*k),'?',font=f,fill='white',anchor='mm')
        elif name=='working_in_background':wheel(18,50,8)
    elif name=='busy':
        wheel(23,30,17);stroke([(23,19),(23,30),(29,34)],RED,2.5)
    elif name=='precision_select':
        wheel(24,26,10)
        for p in [[(24,5),(24,19)],[(24,33),(24,47)],[(4,26),(17,26)],[(31,26),(45,26)]]: stroke(p,JADE,2.3)
        disk(24,26,2.1,RED)
    elif name=='text_select':
        polygon([(9,8),(27,8),(27,12),(21,14),(21,48),(27,50),(27,54),(9,54),(9,50),(15,48),(15,14),(9,12)],GOLD)
    elif name=='handwriting':
        polygon([(4,56),(8,39),(13,38),(29,11),(35,15),(18,43),(18,47)],GOLD)
        d.polygon(points([(4,56),(8,44),(12,48)]),fill=INK)
        stroke([(17,39),(21,40),(24,47),(30,44)],RED,2.5)
    elif name=='unavailable':
        wheel(22,28,16);stroke([(12,18),(32,38)],RED,4.4)
    elif 'resize' in name:
        cx,cy=state[2];a={'vertical_resize':90,'horizontal_resize':0,'diagonal_resize_nwse':45,'diagonal_resize_nesw':-45}[name]
        arrow(cx,cy,a,51)
    elif name=='move':
        arrow(27,28,90,43);arrow(27,28,0,43);disk(27,28,4.4,RED)
    elif name=='alternate_select':
        arrow(20,25,-90,42,False)
    elif name in ('link_select','person_select'):
        polygon([(10,28),(10,10),(11,7),(13,6),(16,7),(17,10),(17,23),(20,21),(24,23),(27,22),(30,25),(34,25),(36,29),(36,39),(30,49),(17,49),(13,43),(5,33),(5,29),(7,28),(13,33)],'#ffe7ac')
        if name=='person_select':
            disk(27,45,9,JADE); d.ellipse((24*k,39*k,30*k,45*k), fill=CREAM); d.pieslice((21*k,46*k,33*k,55*k),180,360,fill=CREAM)
    elif name=='location_select':
        polygon([(19,52),(7,33),(4,25),(5,16),(10,10),(18,7),(26,8),(32,14),(34,21),(32,30)],RED)
        disk(19,22,6,GOLD)
    return im

def make_cur(im, hotspot):
    entries=[]; blocks=[]; offset=6+16*len(SIZES)
    for s in SIZES:
        thumb=im.resize((s,s),Image.Resampling.LANCZOS)
        bottom=thumb.transpose(Image.Transpose.FLIP_TOP_BOTTOM)
        stride=((s+31)//32)*4;mask=bytearray(stride*s)
        for i,alpha in enumerate(bottom.getchannel('A').tobytes()):
            y,x=divmod(i,s)
            if not alpha: mask[y*stride+x//8] |= 128>>(x%8)
        buf=bottom.tobytes('raw','BGRA')
        dib=struct.pack('<IiiHHIIiiII',40,s,2*s,1,32,0,len(buf),0,0,0,0)+buf+mask
        entries.append(struct.pack('<BBBBHHII',s%256,s%256,0,0,*(round(v*s/64) for v in hotspot),len(dib),offset))
        blocks.append(dib);offset+=len(dib)
    return struct.pack('<HHH',0,2,len(entries))+b''.join(entries+blocks)
