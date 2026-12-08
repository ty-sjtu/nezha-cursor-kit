"""Encode PNG/Pillow artwork as a Windows RIFF animated cursor."""
from io import BytesIO
import math
import struct

from PIL import Image

from make_theme import make_cur, SIZES


def _chunk(tag, payload):
    return tag + struct.pack("<I", len(payload)) + payload + (b"\0" if len(payload) % 2 else b"")


def _ani_frame(frame, hotspot):
    base = make_cur(frame, hotspot)
    dir_end = 6 + 16 * len(SIZES)
    cur = bytearray(base[:dir_end])
    for i, size in enumerate(SIZES):
        entry = 6 + 16 * i
        length, off = struct.unpack_from("<II", base, entry + 8)
        data = base[off:off + length]
        if size >= 128:
            # Windows' ANI loader rejects embedded CURs with high resource offsets,
            # even when its standalone CUR loader accepts the same file.
            thumb = frame.resize((size, size), Image.Resampling.LANCZOS)
            png = BytesIO()
            thumb.save(png, "PNG")
            data = png.getvalue()
            if size == 128 and len(cur) + len(data) >= 65536:
                png = BytesIO()
                thumb.quantize(colors=256, method=Image.Quantize.FASTOCTREE).save(png, "PNG")
                data = png.getvalue()
        xy = (min(size - 1, round(v * size / 64)) for v in hotspot)
        struct.pack_into("<2H2I", cur, entry + 4, *xy, len(data), len(cur))
        cur.extend(data)
    return cur


def encode_ani(frames, hotspot, rates):
    """Encode ordered RGBA frames with a shared 64-unit hotspot and durations in 1/60 s."""
    frames, rates = list(frames), list(rates)
    if not frames or len(frames) != len(rates):
        raise ValueError("Provide one duration for each frame")
    if any(type(rate) is not int or not 1 <= rate <= 0xffffffff for rate in rates):
        raise ValueError("Frame durations must be positive 32-bit integer jiffies")
    if any(not isinstance(frame, Image.Image) or frame.mode != "RGBA" or
           frame.size != frames[0].size or frame.width != frame.height for frame in frames):
        raise ValueError("Frames must be square, equally sized RGBA images")
    if len(hotspot) != 2 or any(not isinstance(v, (float, int)) or not math.isfinite(v)
                                or not 0 <= v < 64 for v in hotspot):
        raise ValueError("Hotspot must be a point inside the 64-unit design grid")

    icons = b"fram" + b"".join(_chunk(b"icon", _ani_frame(frame, hotspot)) for frame in frames)
    count = len(frames)
    # AF_ICON with no sequence chunk makes step i play frame i.
    header = struct.pack("<9I", 36, count, count, 0, 0, 0, 0, rates[0], 1)
    timing = struct.pack("<%dI" % count, *rates)
    return _chunk(b"RIFF", b"ACON" + _chunk(b"anih", header) +
                  _chunk(b"rate", timing) + _chunk(b"LIST", icons))
