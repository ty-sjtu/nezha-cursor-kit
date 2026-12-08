"""Compose Nezha key art with a stationary, high-contrast cursor badge."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageStat

from ani_pack import encode_ani
from make_theme import STATES, render
from preview_animated import write_preview

ROOT = Path(__file__).resolve().parent
ART = ROOT
# Long holds for idle and precision work; short successive poses for the somersault.
ACTIONS = [
    ('插兜歪嘴笑', (51,12,9,24)), ('挠头偷瞄', (24,12,24,12)),
    ('单脚踩轮', (12,12,12,12)), ('风轮栽跟头', (8,7,7,10)),
    ('眯眼套圈', (24,12,24,12)), ('眯眼瞅卷轴', (30,12,36,18)),
    ('蹲地画圈', (18,12,12,18)), ('叉手扮鬼脸', (24,12,24,12)),
    ('踮脚举红绫', (20,12,16,12)), ('鼓腮扯红绫', (20,12,16,12)),
    ('歪身劈枪', (18,12,16,14)), ('蹲身挑枪', (18,12,16,14)),
    ('踩轮开溜', (10,10,10,10)), ('莲台蹦高', (24,12,18,18)),
    ('勾手挑衅', (24,12,20,16)), ('金杖点地', (22,12,18,20)),
    ('假正经作揖', (24,14,28,18)),
]
K = 4  # 64 design units -> 256px masters.


def dividers(mask, n, vertical=False):
    # Place cuts in the nearest clear gutter, not through a tilted blade.
    if vertical:
        mask = mask.transpose(Image.Transpose.TRANSPOSE)
    w = mask.width
    data = mask.tobytes()
    projection = [sum(data[x::w]) for x in range(w)]
    marks = [0]
    for i in range(1,n):
        mid = round(i*w/n)
        d = max(1,round(.12*w/n))
        marks.append(min(range(mid-d,mid+d+1), key=lambda x:(projection[x], abs(x-mid))))
    return marks+[w]


def atlas_rows(path, count):
    sheet = Image.open(path).convert('RGBA')
    alpha = sheet.getchannel('A')
    if ImageStat.Stat(alpha).extrema[0][0] != 0:
        raise ValueError(f'{path}: sprite atlas has no transparency')
    hard = alpha.point(lambda a: int(a>90))
    ys = dividers(hard,count,True)
    for row,(top,bottom) in enumerate(zip(ys,ys[1:])):
        band=sheet.crop((0,top,sheet.width,bottom))
        # Atlas A's cartwheel row has five drawings. Select launch through landing.
        extra_pose = path.stem=='atlas-a' and row==3
        xs=dividers(hard.crop((0,top,sheet.width,bottom)),5 if extra_pose else 4)
        if extra_pose:
            xs=xs[1:]
        poses=[]
        for left,right in zip(xs,xs[1:]):
            tile=band.crop((left,0,right,band.height))
            box=tile.getchannel('A').point(lambda a: 255 if a>104 else 0).getbbox()
            if not box:
                raise ValueError(f'{path}: missing pose at {left}, {top}')
            # A small halo stays with the figure; near-invisible matte speckles don't drive layout.
            l,t,r,b=box
            poses.append(tile.crop((max(0,l-2),max(0,t-2),min(tile.width,r+2),min(tile.height,b+2))))
        yield poses


def badge(state):
    original=render(state)
    box=original.getchannel('A').getbbox()
    glyph=original.crop(box)
    scale=min(25*K/glyph.width,26*K/glyph.height)
    glyph=glyph.resize((round(glyph.width*scale),round(glyph.height*scale)),Image.Resampling.LANCZOS)
    gx,gy=state[2]
    hotspot=(round((K+(gx*8-box[0])*scale)/K),round((K+(gy*8-box[1])*scale)/K))
    # Register a visible point even for badges such as the open vertical text caret.
    draw=ImageDraw.Draw(glyph)
    x,y=(hotspot[0]-1)*K,(hotspot[1]-1)*K
    draw.ellipse((x-1.2*K,y-1.2*K,x+1.2*K,y+1.2*K), fill='#49302b')
    return glyph,hotspot


def compose(state,poses):
    glyph,hotspot=badge(state)
    scale=min(55*K/max(p.width for p in poses),58*K/max(p.height for p in poses))
    frames=[]
    for p in poses:
        frame=Image.new('RGBA',(64*K,64*K))
        p=p.resize((round(p.width*scale),round(p.height*scale)),Image.Resampling.LANCZOS)
        # Anchor at the feet; a crouch must shrink the silhouette, not zoom the hero in.
        frame.alpha_composite(p, (round(36*K-p.width/2),63*K-p.height))
        frame.alpha_composite(glyph,(K,K))
        frames.append(frame)
    return frames,hotspot


def main(out_dir=ROOT):
    atlases = [(ART/f'atlas-{key}.png', count) for key, count in zip('abcd', (4,4,4,5))]
    missing = [path.name for path, _ in atlases if not path.is_file()]
    if missing:
        raise FileNotFoundError(f'Place your own transparent PNG atlases in {ART}. Missing: {", ".join(missing)}')
    rows=[]
    for path,count in atlases:
        for poses in atlas_rows(path,count):
            idx=len(rows)
            state=STATES[idx]
            frames,hotspot=compose(state,poses)
            name,rates=ACTIONS[idx]
            payload=encode_ani(frames,hotspot,rates)
            (out_dir/(state[0]+'.ani')).write_bytes(payload)
            rows.append((state[1],name,frames,rates))
    write_preview(rows, out_dir/'哪吒版-17种动作.gif', title_text='哪吒版 · 十七式')
    print(f'Built {len(rows)} animated cursors and 1 GIF.')


if __name__=='__main__':
    try:
        main()
    except (OSError, ValueError) as exc:
        raise SystemExit(str(exc)) from exc
