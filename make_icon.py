#!/usr/bin/env python3
"""Elkészíti a program ikonját: zene_dupe_kereso.ico (16-256 px), ikon_256.png és ikon_elonezet.png.

Az ikon motívuma: két egymásra csúszó hanghullám (egy fehér és egy borostyánsárga) = egy szám és
a másolata. Kis méretben (<= 32 px) egyszerűsített, kevesebb oszlopos változatot rajzol, hogy
olvasható maradjon. Futtatás: python make_icon.py   (kell hozzá a Pillow)
"""
import base64
import io
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFilter

OUT = Path(__file__).resolve().parent
BASE = 1024                                   # ekkora vászonra rajzolunk, majd kicsinyítünk
BG_TOP, BG_BOTTOM = (96, 66, 224), (38, 24, 120)
AMBER, WHITE = (255, 194, 51), (255, 255, 255)


def gradient_square(size):
    top, bot = BG_TOP, BG_BOTTOM
    col = Image.new("RGB", (1, size))
    for y in range(size):
        t = y / (size - 1)
        col.putpixel((0, y), tuple(round(top[i] + (bot[i] - top[i]) * t) for i in range(3)))
    return col.resize((size, size))


def bars_layer(heights, bar_w, gap, dx, dy, color):
    """Függőleges, lekerekített oszlopok (hanghullám) egy átlátszó rétegen."""
    layer = Image.new("RGBA", (BASE, BASE), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    total = len(heights) * bar_w + (len(heights) - 1) * gap
    x = (BASE - total) // 2 + dx
    cy = BASE // 2 + dy
    for h in heights:
        half = int(h * 372)
        d.rounded_rectangle((x, cy - half, x + bar_w, cy + half), radius=bar_w // 2, fill=color + (255,))
        x += bar_w + gap
    return layer


def render(px, simple):
    """Egy ikonméret kirajzolása (px x px)."""
    if simple:     # kis méretben: 3 vastag oszlop
        heights, bar_w, gap, off = (0.55, 1.0, 0.55), 170, 70, 62
    else:          # nagy méretben: 5 oszlop
        heights, bar_w, gap, off = (0.38, 0.68, 1.0, 0.68, 0.42), 100, 46, 50
    back = bars_layer(heights, bar_w, gap, -off, -off, AMBER)
    front = bars_layer(heights, bar_w, gap, off, off, WHITE)
    # az elülső oszlopok körül kivágunk egy keskeny sávot a hátsóból, hogy elváljanak
    halo = front.getchannel("A").filter(ImageFilter.MaxFilter(25))
    back.putalpha(ImageChops.subtract(back.getchannel("A"), halo))

    margin = 28
    inner = BASE - 2 * margin
    bg = gradient_square(inner).convert("RGBA")
    mask = Image.new("L", (inner, inner), 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, inner - 1, inner - 1), radius=int(inner * 0.22), fill=255)
    bg.putalpha(mask)

    canvas = Image.new("RGBA", (BASE, BASE), (0, 0, 0, 0))
    canvas.alpha_composite(bg, (margin, margin))
    shape_mask = Image.new("L", (BASE, BASE), 0)
    shape_mask.paste(mask, (margin, margin))
    for layer in (back, front):                  # az oszlopok ne lógjanak ki a lekerekített négyzetből
        layer.putalpha(ImageChops.multiply(layer.getchannel("A"), shape_mask))
        canvas.alpha_composite(layer)
    return canvas.resize((px, px), Image.LANCZOS)


def main():
    sizes = (16, 24, 32, 48, 64, 128, 256)
    frames = [render(s, simple=(s <= 32)) for s in sizes]
    big = frames[-1]
    # a legnagyobb képkocka az első, a többit a Pillow a saját (kézzel rajzolt) méretükben menti
    big.save(OUT / "zene_dupe_kereso.ico", format="ICO", sizes=[(s, s) for s in sizes],
             append_images=frames[:-1])
    big.save(OUT / "ikon_256.png")

    # előnézet: a fő méretek egymás mellett, sötét és világos háttéren
    sheet = Image.new("RGBA", (1320, 420), (255, 255, 255, 255))
    d = ImageDraw.Draw(sheet)
    d.rectangle((660, 0, 1320, 420), fill=(30, 30, 36, 255))
    for half, x0 in ((0, 20), (1, 680)):
        x = x0
        for s in (256, 128, 64, 32, 16):
            frame = frames[sizes.index(s)]
            sheet.alpha_composite(frame, (x, 20 + (256 - s) // 2))
            x += s + 24
        # ugyanazok kinagyítva, hogy a 16-32 px-es változat részletei látsszanak
        x = x0
        for s in (32, 16):
            zoom = frames[sizes.index(s)].resize((s * 5, s * 5), Image.NEAREST)
            sheet.alpha_composite(zoom, (x, 300 - (s * 5 - 80) // 2 if s == 16 else 270))
            x += s * 5 + 30
    sheet.convert("RGB").save(OUT / "ikon_elonezet.png")

    # a programba beágyazott (64 px-es) PNG base64-ben
    buf = io.BytesIO()
    frames[sizes.index(64)].save(buf, format="PNG", optimize=True)
    b64 = base64.b64encode(buf.getvalue()).decode()
    (OUT / "ikon_64.b64.txt").write_text(b64, encoding="ascii")
    print("kész:", ", ".join(p.name for p in sorted(OUT.glob("ikon*")) + [OUT / "zene_dupe_kereso.ico"]),
          f"| beágyazott PNG: {len(b64)} karakter")


if __name__ == "__main__":
    main()
