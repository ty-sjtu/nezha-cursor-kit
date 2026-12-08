import ctypes
from ctypes import wintypes
from io import BytesIO
import os
from pathlib import Path
import struct
import tempfile
import unittest

from PIL import Image

from ani_pack import encode_ani
from make_theme import SIZES, make_cur


def chunks(data):
    offset = 0
    while offset < len(data):
        tag, size = struct.unpack_from("<4sI", data, offset)
        start = offset + 8
        yield tag, data[start:start + size]
        offset = start + size + (size % 2)
    if offset != len(data):
        raise AssertionError("Bad RIFF chunk boundary")


class AniTests(unittest.TestCase):
    def setUp(self):
        self.frames = [Image.new("RGBA", (64, 64), c) for c in ("red", "gold")]

    def test_frame_order_rates_and_all_resolutions(self):
        hot = (5, 12)
        encoded = encode_ani(self.frames, hot, [4, 11])
        [(tag, acon)] = chunks(encoded)
        self.assertEqual((tag, acon[:4]), (b"RIFF", b"ACON"))
        top = dict(chunks(acon[4:]))
        self.assertEqual(struct.unpack("<9I", top[b"anih"]), (36, 2, 2, 0, 0, 0, 0, 4, 1))
        self.assertEqual(struct.unpack("<2I", top[b"rate"]), (4, 11))
        self.assertEqual(top[b"LIST"][:4], b"fram")
        layers = list(chunks(top[b"LIST"][4:]))
        self.assertEqual(len(layers), len(self.frames))
        for (tag, cur), frame in zip(layers, self.frames):
            self.assertEqual(tag, b"icon")
            self.assertEqual(struct.unpack_from("<3H", cur), (0, 2, len(SIZES)))
            original = make_cur(frame, hot)
            for i, size in enumerate(SIZES):
                entry = 6 + 16 * i
                self.assertEqual(cur[entry:entry + 8], original[entry:entry + 8])
                n, off = struct.unpack_from("<II", cur, entry + 8)
                self.assertLess(off, 65536)
                if size >= 128:
                    thumb = Image.open(BytesIO(cur[off:off + n]))
                    self.assertEqual(thumb.size, (size, size))
                    self.assertEqual(thumb.getpixel((0, 0)), frame.getpixel((0, 0)))
                else:
                    n0, off0 = struct.unpack_from("<II", original, entry + 8)
                    self.assertEqual(cur[off:off + n], original[off0:off0 + n0])

    def test_hotspots_stay_within_small_frames(self):
        encoded = encode_ani(self.frames[:1], (63, 63), [6])
        cur = encoded[encoded.index(b"icon") + 8:]
        for i, size in enumerate(SIZES):
            xy = struct.unpack_from("<2H", cur, 6 + i * 16 + 4)
            self.assertEqual(xy, (min(size - 1, round(63 * size / 64)),) * 2)

    def test_inconsistent_input_rejected(self):
        for frames, hot, rates in [
            ([], (0, 0), []), (self.frames, (0, 0), [1]),
            (self.frames, (-1, 0), [1, 2]), (self.frames, (64, 2), [1, 2]),
            (self.frames, (0, 0), [0, 2]), (self.frames, (0, 0), [1.5, 2]),
            ([self.frames[0], Image.new("RGBA", (32, 32))], (0, 0), [1, 2]),
            ([Image.new("RGB", (32, 32))], (0, 0), [1]),
            ([Image.new("RGBA", (32, 40))], (0, 0), [1]),
        ]:
            with self.subTest(hot=hot, rates=rates), self.assertRaises(ValueError):
                encode_ani(frames, hot, rates)

    @unittest.skipUnless(os.name == "nt", "Windows native cursor loader")
    def test_windows_loader(self):
        dll = ctypes.WinDLL("user32", use_last_error=True)
        load = dll.LoadCursorFromFileW
        load.argtypes, load.restype = [wintypes.LPCWSTR], wintypes.HANDLE
        destroy = dll.DestroyCursor
        destroy.argtypes, destroy.restype = [wintypes.HANDLE], wintypes.BOOL
        info = dll.GetCursorFrameInfo
        pointer = ctypes.POINTER(wintypes.DWORD)
        info.argtypes = [wintypes.HANDLE, wintypes.DWORD, wintypes.DWORD, pointer, pointer]
        info.restype = wintypes.HANDLE
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "sample.ani"
            path.write_bytes(encode_ani(self.frames, (5, 12), [4, 11]))
            cursor = load(str(path))
            self.assertTrue(cursor, "LoadCursorFromFileW error %d" % ctypes.get_last_error())
            try:
                for i, expected in enumerate((4, 11)):
                    delay, steps = wintypes.DWORD(), wintypes.DWORD()
                    self.assertTrue(info(cursor, 0, i, ctypes.byref(delay), ctypes.byref(steps)))
                    self.assertEqual((delay.value, steps.value), (expected, 2))
            finally:
                destroy(cursor)


if __name__ == "__main__":
    unittest.main()
