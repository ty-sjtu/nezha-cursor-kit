"""Build the Windows download from an explicit allowlist (no source art)."""
from pathlib import Path
from tempfile import NamedTemporaryFile
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo


ROLES = (
    "normal_select", "help_select", "working_in_background", "busy", "precision_select",
    "text_select", "handwriting", "unavailable", "vertical_resize", "horizontal_resize",
    "diagonal_resize_nwse", "diagonal_resize_nesw", "move", "alternate_select",
    "link_select", "location_select", "person_select",
)
FILES = [f"{name}.ani" for name in ROLES] + [
    "install.cmd", "restore.cmd", "theme.ps1", "哪吒版-17种动作.gif",
    "安装说明.txt", "LICENSE", "ARTWORK.txt",
]


def main():
    root = Path(__file__).resolve().parent
    missing = [name for name in FILES if not (root / name).is_file() or (root / name).is_symlink()]
    if missing:
        raise SystemExit("Missing release file(s) or symbolic links: " + ", ".join(missing))

    archive = root / "dist" / "nezha-cursors-windows-v1.0.0.zip"
    archive.parent.mkdir(exist_ok=True)
    with NamedTemporaryFile(dir=archive.parent, delete=False) as stream:
        temp = Path(stream.name)
    try:
        with ZipFile(temp, "w") as z:
            for name in FILES:
                # Fixed timestamps keep downloads identical for identical inputs.
                z.writestr(ZipInfo(name), (root / name).read_bytes(), compress_type=ZIP_DEFLATED)
        temp.replace(archive)
    finally:
        temp.unlink(missing_ok=True)
    print(f"Packed {len(FILES)} files: dist/{archive.name}")


if __name__ == "__main__":
    main()
