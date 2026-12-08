import importlib.util
import os
import tempfile
from pathlib import Path
import unittest
from unittest.mock import patch

from PIL import Image, ImageFont, ImageSequence


class PreviewTest(unittest.TestCase):
    def test_cursor_font_overrides_apply_to_preview_and_badge(self):
        from build_animation import badge
        from make_theme import STATES
        from preview_animated import write_preview

        with tempfile.TemporaryDirectory() as folder:
            missing = str(Path(folder) / "missing-font.ttf")
            with patch.dict(os.environ, CURSOR_FONT_BOLD=missing):
                with self.assertRaisesRegex(OSError, "CURSOR_FONT_BOLD"):
                    badge(STATES[1])
            # The preview must not silently use a different, installed regular font.
            with patch.dict(os.environ, CURSOR_FONT=missing):
                with self.assertRaisesRegex(OSError, "CURSOR_FONT"):
                    write_preview([("name", "pose", [Image.new("RGBA", (32,32))], [6])],
                                  Path(folder) / "unused.gif")

    def test_two_cursor_loops_keep_their_individual_frame_delays(self):
        self.assertIsNotNone(importlib.util.find_spec("preview_animated"),
                             "Animated preview writer is missing")
        from preview_animated import write_preview

        def solid(color):
            return Image.new("RGBA", (32, 32), color)

        rows = [
            ("正常选择", "踏云", [solid("#ff00ff"), solid("#00ffff")], [6, 12]),
            ("忙碌", "转圈", [solid("#00ff00"), solid("#0000ff")], [12, 6]),
        ]
        with tempfile.TemporaryDirectory() as temp:
            destination = Path(temp) / "preview.gif"
            # This tests GIF timing, independently of installed Chinese fonts.
            with patch("preview_animated.load_font", side_effect=lambda *args: ImageFont.load_default()):
                write_preview(rows, destination)
            with Image.open(destination) as gif:
                self.assertEqual(gif.info["loop"], 0)
                observations = []
                delays = []
                for frame in ImageSequence.Iterator(gif):
                    colors = frame.convert("RGB").getcolors(maxcolors=256)
                    def contains(color):
                        return any(n > 200 and max(abs(a - b) for a, b in zip(c, color)) < 12
                                   for n, c in colors)
                    observations.append((contains((255, 0, 255)), contains((0, 255, 0))))
                    delays.append(frame.info["duration"])
            self.assertEqual(observations, [(True, True), (False, True), (False, False)])
            self.assertEqual(delays, [100, 100, 100])


if __name__ == "__main__":
    unittest.main()
