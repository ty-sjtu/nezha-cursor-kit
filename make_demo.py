"""Generate original geometric sample art; never overwrite an existing atlas."""
from colorsys import hsv_to_rgb
from pathlib import Path

from PIL import Image, ImageDraw


def main():
    folder = Path(__file__).resolve().parent
    paths = [folder / f"atlas-{key}.png" for key in "abcd"]
    for path in paths:
        if path.exists() or path.is_symlink():
            raise SystemExit(f"Not overwriting {path.name}. Use an empty atlas folder.")

    folder.mkdir(exist_ok=True)
    role = 0
    for path, rows in zip(paths, (4, 4, 4, 5)):
        sheet = Image.new("RGBA", (320, rows * 64))
        draw = ImageDraw.Draw(sheet)
        for row in range(rows):
            frames = 5 if path == paths[0] and row == 3 else 4
            color = tuple(round(v * 255) for v in hsv_to_rgb(role / 17, .65, .85))
            for i in range(frames):
                x, y = (2 * i + 1) * sheet.width // (2 * frames), 64 * row + 32
                draw.ellipse((x-17, y-17, x+17, y+17), fill=color, outline="#263346", width=3)
                # Orbit a light bead. The five-pose row has an unused leading pose.
                dx, dy = [(16, 0), (0, 16), (-16, 0), (0, -16)][i % 4]
                draw.ellipse((x+dx-8, y+dy-8, x+dx+8, y+dy+8),
                             fill="#fff1a8", outline="#263346", width=2)
            role += 1
        with path.open("xb") as stream:
            sheet.save(stream, format="PNG")
    print("Created four geometric demo atlases. Next: python build_animation.py")


if __name__ == "__main__":
    main()
