"""Run the release helpers in disposable directories, never over real artwork."""
import contextlib
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from zipfile import ZipFile

from build_animation import atlas_rows
from make_theme import STATES


ROOT = Path(__file__).resolve().parent


class ReleaseTools(unittest.TestCase):
    @contextlib.contextmanager
    def sandbox(self, tool):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            shutil.copyfile(ROOT / tool, root / tool)
            def run():
                return subprocess.run([sys.executable, "-B", str(root / tool)],
                                      capture_output=True, cwd=root.parent)
            yield root, run

    def test_demo_supplies_all_animation_rows(self):
        with self.sandbox("make_demo.py") as (root, run):
            result = run()
            self.assertEqual(result.returncode, 0, result.stderr)
            for key, count in zip("abcd", [4, 4, 4, 5]):
                rows = list(atlas_rows(root / f"atlas-{key}.png", count))
                self.assertEqual(len(rows), count)
                for row in rows:
                    self.assertEqual(len({pose.tobytes() for pose in row}), 4)

    def test_demo_refuses_a_partial_existing_set(self):
        with self.sandbox("make_demo.py") as (root, run):
            dest = root
            last = dest / "atlas-d.png"
            last.write_bytes(b"my art")
            self.assertNotEqual(run().returncode, 0)
            self.assertEqual(list(dest.glob("atlas-*.png")), [last])
            self.assertEqual(last.read_bytes(), b"my art")

    def test_package_is_flat_complete_and_excludes_other_files(self):
        with self.sandbox("package_release.py") as (root, run):
            required = [f"{s[0]}.ani" for s in STATES] + [
                "install.cmd", "restore.cmd", "theme.ps1", "哪吒版-17种动作.gif",
                "安装说明.txt", "LICENSE", "ARTWORK.txt",
            ]
            for name in required + ["private.ani", "secret.log"]:
                (root / name).write_bytes(name.encode())
            result = run()
            self.assertEqual(result.returncode, 0, result.stderr)
            archive = root / "dist" / "nezha-cursors-windows-v1.0.0.zip"
            with ZipFile(archive) as z:
                self.assertCountEqual(z.namelist(), required)
                for name in required:
                    self.assertEqual(z.read(name), name.encode())
            before = archive.read_bytes()
            (root / "LICENSE").unlink()
            self.assertNotEqual(run().returncode, 0)
            self.assertEqual(archive.read_bytes(), before)


if __name__ == "__main__":
    unittest.main()
