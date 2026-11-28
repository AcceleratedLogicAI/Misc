#!/usr/bin/env python3
"""Generate label sprite atlas for the C renderer (name tags / in-world text)."""
import struct, sys
from PIL import Image, ImageDraw, ImageFont

FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"

LABELS = [
    "Ninja", "Quackity", "Skeppy", "Suor-Huo", "cornflower", "InProper",
    "BadBoyHalo", "Technoblade", "Go", "3", "2", "1", "0",
    "The 3rd annual Hunger Games",
]
# regions (name, size_px) - big text for "Go"/countdown
SIZES = {"Go": 210, "3": 210, "2": 210, "1": 210, "0": 210}


def render(text, px, shadow=True, outline=None):
    font = ImageFont.truetype(FONT, px)
    bbox = font.getbbox(text)
    w = bbox[2] - bbox[0] + px // 3
    h = bbox[3] - bbox[1] + px // 3
    pad = max(3, px // 12)
    img = Image.new("RGBA", (w + 2 * pad, h + 2 * pad), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    ox = pad - bbox[0]
    oy = pad - bbox[1]
    if shadow:
        off = max(2, px // 12)
        d.text((ox + off, oy + off), text, font=font, fill=(0, 0, 0, 190))
    if outline:
        ow = max(2, px // 10)
        for dx in range(-ow, ow + 1, max(1, ow // 2)):
            for dy in range(-ow, ow + 1, max(1, ow // 2)):
                if dx * dx + dy * dy <= ow * ow:
                    d.text((ox + dx, oy + dy), text, font=font, fill=outline)
    d.text((ox, oy), text, font=font, fill=(255, 255, 255, 255))
    return img


def main(out_path):
    entries = []
    for name in LABELS:
        px = SIZES.get(name, 40)
        if name in ("Go", "3", "2", "1", "0"):
            img = render(name, px, shadow=True, outline=(20, 16, 0, 255))
            # tint gold like the in-game floating text
            px_data = img.load()
            for y in range(img.height):
                for x in range(img.width):
                    r, g, b, a = px_data[x, y]
                    if a > 40 and r > 150 and g > 150 and b > 150:
                        px_data[x, y] = (250, 235, 120, a)
        else:
            img = render(name, px, shadow=True)
        entries.append((name, img))

    with open(out_path, "wb") as f:
        f.write(b"LBL1")
        f.write(struct.pack("<i", len(entries)))
        for name, img in entries:
            nb = name.encode()[:31]
            f.write(struct.pack("<32s", nb))
            f.write(struct.pack("<ii", img.width, img.height))
            f.write(img.tobytes())
    print(f"wrote {out_path}: {len(entries)} labels")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "labels.bin")
