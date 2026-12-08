"""Render the animated cursor collection using the Windows frame delays."""
from bisect import bisect_right
from itertools import accumulate
from math import ceil, lcm
from PIL import Image, ImageDraw
from make_theme import load_font


def write_preview(rows, out_path, title_text='哪吒 · 风火指针'):
    """Write a looping GIF; rates are integer Windows jiffies (1/60 s)."""
    if not rows:
        raise ValueError("A preview needs at least one cursor")
    columns = min(len(rows), 3)
    margin, gap, card_w, card_h, header_h, art_size = 24, 10, 344, 103, 100, 91
    grid_rows = ceil(len(rows) / columns)
    width = 2 * margin + columns * card_w + (columns - 1) * gap
    height = header_h + grid_rows * (card_h + gap) + margin - gap
    base = Image.new("RGB", (width, height), "#efe8da")
    draw = ImageDraw.Draw(base)
    sub_font = load_font("msyh.ttc", 16, "CURSOR_FONT")
    title = load_font("msyhbd.ttc", 29, "CURSOR_FONT_BOLD")
    name_font = load_font("msyhbd.ttc", 20, "CURSOR_FONT_BOLD")
    draw.rectangle((0, 0, width, header_h - 14), fill="#38292e")
    draw.rectangle((margin, 20, margin + 4, 63), fill="#ff7058")
    draw.text((margin + 17, 12), title_text, font=title, fill="#ffefcd")
    draw.text((margin + 18, 52), f"动态预览   /   {len(rows)} 种 Windows 光标状态",
              font=sub_font, fill="#edc6a6")

    tiles = []
    for i, (name, action, frames, rates) in enumerate(rows):
        if not frames or len(frames) != len(rates) or any(t < 1 or int(t) != t for t in rates):
            raise ValueError(f"Invalid frame sequence for {name}")
        row, col = divmod(i, columns)
        count_in_row = min(columns, len(rows) - row * columns)
        x = margin + (columns - count_in_row) * (card_w + gap) // 2 + col * (card_w + gap)
        y = header_h + row * (card_h + gap)
        dark = i % 2 == 1
        bg, ink, muted, line = (("#343a3a", "#fff1d2", "#f2c099", "#60655b") if dark else
                               ("#fffbef", "#39282a", "#885037", "#e5d5b7"))
        draw.rounded_rectangle((x, y, x + card_w - 1, y + card_h - 1),
                               radius=12, fill=bg, outline=line)
        draw.line((x + 113, y + 20, x + 113, y + card_h - 20), fill=line)
        draw.text((x + 130, y + 23), name, fill=ink, font=name_font)
        draw.text((x + 130, y + 59), action, fill=muted, font=sub_font)
        thumbs = []
        for source in frames:
            icon = source.resize((art_size, art_size), Image.Resampling.LANCZOS)
            tile = Image.new("RGB", icon.size, bg)
            tile.paste(icon, mask=icon.getchannel("A"))
            thumbs.append(tile)
        tiles.append(((x + 11, y + (card_h - art_size) // 2), thumbs, list(accumulate(rates))))

    # One palette for the complete animation keeps the card text and colors stable.
    samples = [tile for _, thumbs, _ in tiles for tile in thumbs]
    band_cols = max(1, width // art_size)
    swatches = Image.new("RGB", (width, height + ceil(len(samples) / band_cols) * art_size), "#efe8da")
    swatches.paste(base)
    for i, sample in enumerate(samples):
        swatches.paste(sample, (i % band_cols * art_size, height + i // band_cols * art_size))
    palette = swatches.quantize(colors=256)
    base = base.quantize(palette=palette, dither=Image.Dither.NONE)
    tiles = [(xy, [im.quantize(palette=palette, dither=Image.Dither.NONE) for im in thumbs], ends)
             for xy, thumbs, ends in tiles]

    # Exact joint period when practical. For disparate periods replay up to six
    # seconds (at least one full cycle of the slowest cursor) at actual speed.
    periods = [ends[-1] for _, _, ends in tiles]
    horizon = min(lcm(*periods), max(360, max(periods)))
    ticks = {0, horizon}
    for _, _, ends in tiles:
        for start in range(0, horizon, ends[-1]):
            ticks.update(start + end for end in ends if start + end < horizon)
    ticks = sorted(ticks)
    pages, delays = [], []
    for t, next_t in zip(ticks, ticks[1:]):
        page = base.copy()
        for xy, thumbs, ends in tiles:
            page.paste(thumbs[bisect_right(ends, t % ends[-1])], xy)
        pages.append(page)
        # GIF delays are centiseconds. Round endpoints to prevent accumulating error.
        delays.append(10 * (round(next_t * 100 / 60) - round(t * 100 / 60)))
    pages[0].save(out_path, format="GIF", save_all=True, append_images=pages[1:],
                  duration=delays, loop=0, disposal=1, optimize=False)
