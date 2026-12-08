"""Release check against the actual shipped ANI bytes at Windows' ordinary 32px size."""
import struct
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from PIL import Image

from make_theme import STATES


def chunks(b):
    i = 0
    while i < len(b):
        tag, length = struct.unpack_from('<4sI', b, i)
        yield tag, b[i+8:i+8+length]
        i += 8 + length + length % 2


class AnimationAssets(unittest.TestCase):
    def test_builder_lists_missing_input_atlases_before_rendering(self):
        from build_animation import main

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root/'atlas-a.png').touch()
            with patch('build_animation.ART', root):
                with self.assertRaisesRegex(FileNotFoundError, r'atlas-b\.png.*atlas-c\.png.*atlas-d\.png'):
                    main(root)
            self.assertFalse(list(root.glob('*.ani')))

    def test_each_windows_role_has_real_motion_away_from_its_fixed_hotspot(self):
        root = Path(__file__).resolve().parent
        missing = [s[0] for s in STATES if not (root/(s[0]+'.ani')).is_file()]
        if not any(root.glob('*.ani')):
            self.skipTest('Source-only checkout: no .ani artifacts; build all 17 to validate release assets.')
        self.assertFalse(missing, f'Missing animated roles: {missing}')
        distinct_roles = set()
        for name, *_ in STATES:
            with self.subTest(name=name):
                blob = (root/(name+'.ani')).read_bytes()
                self.assertEqual(blob[:4]+blob[8:12], b'RIFFACON')
                fram = next(v[4:] for k, v in chunks(blob[12:]) if k == b'LIST' and v.startswith(b'fram'))
                hotspots, poses = set(), []
                for k, data in chunks(fram):
                    if k != b'icon':
                        continue
                    self.assertEqual(struct.unpack_from('<H', data, 2)[0], 2)
                    size_count, = struct.unpack_from('<H', data, 4)
                    entries = [struct.unpack_from('<BBBBHHII', data, 6+i*16) for i in range(size_count)]
                    self.assertIn(64, [e[0] for e in entries])
                    entry = next(e for e in entries if e[0] == 32 and e[1] == 32)
                    hx, hy, _, offset = entry[4:]
                    hotspots.add((hx,hy))
                    pixels = Image.frombytes('RGBA',(32,32),data[offset+40:offset+40+4096],'raw','BGRA',0,-1)
                    poses.append(pixels)
                self.assertEqual(len(hotspots), 1, 'Pointer hotspot must not wander')
                self.assertGreaterEqual(len({im.tobytes() for im in poses}), 4)
                hx, hy = hotspots.pop()
                self.assertGreater(poses[0].getpixel((hx,hy))[3], 15, 'Hotspot must have a visible indicator')
                # Ignore the badge zone: at tiny system size the character must visibly change.
                diffs = []
                for im in poses[1:]:
                    delta = sum(max(abs(a-b) for a,b in zip(im.getpixel((x,y)),poses[0].getpixel((x,y)))) > 36
                                for y in range(32) for x in range(32) if x>=15 or y>=15)
                    diffs.append(delta)
                self.assertGreater(max(diffs), 32)
                distinct_roles.add(tuple(im.tobytes() for im in poses))
        self.assertEqual(len(distinct_roles), 17)


if __name__ == '__main__':
    unittest.main()
