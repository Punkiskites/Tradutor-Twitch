"""Gera assets/icon.ico (precisa de Pillow; só é usado por quem quiser redesenhar o ícone)."""
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

S = 1024
img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
d = ImageDraw.Draw(img)
d.rounded_rectangle((32, 32, S - 32, S - 32), radius=220, fill=(145, 70, 255, 255))
d.rounded_rectangle((150, 190, S - 150, 720), radius=110, fill=(255, 255, 255, 255))
d.polygon([(300, 690), (300, 880), (500, 690)], fill=(255, 255, 255, 255))
font = ImageFont.truetype("arialbd.ttf", 380)
d.text((S / 2, 455), "PT", font=font, anchor="mm", fill=(61, 20, 130, 255))

out = Path(__file__).resolve().parent.parent / "assets" / "icon.ico"
out.parent.mkdir(exist_ok=True)
img.save(out, sizes=[(n, n) for n in (16, 24, 32, 48, 64, 128, 256)])
img.resize((256, 256), Image.LANCZOS).save(out.with_suffix(".png"))
print(out)
