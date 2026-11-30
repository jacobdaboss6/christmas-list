"""Put each preview next to its product photo: python compare.py out.jpg name ..."""
import os
import sys

from PIL import Image, ImageDraw

here = os.path.dirname(os.path.abspath(__file__))
work = os.environ.get("WORLD_WORK", os.path.join(here, "..", "..", ".world-work"))
out, names = sys.argv[1], sys.argv[2:]
T, cols = 400, 2
rows = (len(names) + cols - 1) // cols
sheet = Image.new("RGB", (cols * T * 2, rows * T), "#555")
for i, n in enumerate(names):
    x, y = (i % cols) * T * 2, (i // cols) * T
    for k, p in enumerate((os.path.join(here, "..", "..", "images", n + ".jpg"),
                           os.path.join(work, "preview", n + ".png"))):
        if os.path.exists(p):
            im = Image.open(p).convert("RGB")
            im.thumbnail((T - 6, T - 6))
            sheet.paste(im, (x + k * T + 3, y + 3))
    ImageDraw.Draw(sheet).text((x + T + 10, y + 8), n, fill="white")
sheet.save(out, quality=88)
