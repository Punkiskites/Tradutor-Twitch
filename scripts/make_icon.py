"""Gera assets/icon.ico (precisa de Pillow; só é usado por quem quiser redesenhar o ícone)."""
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter

S = 1024


def gradient(c1, c2):
    g = Image.new("RGB", (2, 2))
    mid = tuple((a + b) // 2 for a, b in zip(c1, c2))
    g.putdata([c1, mid, mid, c2])
    return g.resize((S, S), Image.BICUBIC).convert("RGBA")


def tile(c1, c2):
    mask = Image.new("L", (S, S), 0)
    ImageDraw.Draw(mask).rounded_rectangle((24, 24, S - 24, S - 24), radius=232, fill=255)
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    img.paste(gradient(c1, c2), (0, 0), mask)
    return img


def shadow(img, draw_fn):
    layer = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    draw_fn(ImageDraw.Draw(layer), (20, 0, 50, 90), 26)
    img.alpha_composite(layer.filter(ImageFilter.GaussianBlur(22)))
    draw_fn(ImageDraw.Draw(img), None, 0)


def legendas():
    """Tela com play e duas linhas de legenda."""
    img = tile((168, 85, 247), (76, 29, 149))

    def screen(d, color, dy):
        d.rounded_rectangle((150, 220 + dy, 874, 804 + dy), radius=96, fill=color or "white")
        if color:
            return
        d.polygon([(435, 330), (435, 530), (610, 430)], fill=(124, 58, 237))
        d.rounded_rectangle((250, 610, 560, 668), radius=29, fill=(124, 58, 237))
        d.rounded_rectangle((600, 610, 774, 668), radius=29, fill=(196, 181, 253))
        d.rounded_rectangle((250, 702, 420, 748), radius=23, fill=(196, 181, 253))
        d.rounded_rectangle((455, 702, 774, 748), radius=23, fill=(124, 58, 237))

    shadow(img, screen)
    return img


out = Path(__file__).resolve().parent.parent / "assets" / "icon.ico"
out.parent.mkdir(exist_ok=True)
img = legendas()
img.save(out, sizes=[(n, n) for n in (16, 24, 32, 48, 64, 128, 256)])
img.resize((256, 256), Image.LANCZOS).save(out.with_suffix(".png"))
print(out)
