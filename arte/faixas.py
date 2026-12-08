# Faixa vermelha do título ("Especial de Natal") com o texto de cada tema.
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import numpy as np, cv2
A = np.asarray(Image.open('arte-v2.png').convert('RGB')).astype(np.float32)
X0, Y0, X1, Y1 = 640, 128, 1082, 206                    # caixa da faixa na arte
reg = A[Y0:Y1, X0:X1].copy()
r, g, b = reg[..., 0], reg[..., 1], reg[..., 2]
texto = (r > 150) & (g > 115) & (b > 80) & (r - g < 90)    # letras creme
faixa = (r > 90) & (g < 70) & (b < 70)                      # vermelho da faixa
mk = cv2.dilate(texto.astype(np.uint8), np.ones((3, 3), np.uint8), iterations=2).astype(bool)
lim = reg.copy()
H, W = mk.shape
for y in range(H):
    for x in range(W):
        if not mk[y, x]: continue
        x0, x1 = max(0, x - 45), min(W, x + 45)
        ok = faixa[y, x0:x1] & ~mk[y, x0:x1]
        if ok.sum() < 3:
            ys = slice(max(0, y - 3), min(H, y + 4)); ok2 = faixa[ys, x0:x1] & ~mk[ys, x0:x1]
            if ok2.sum(): lim[y, x] = np.median(reg[ys, x0:x1][ok2], 0)
        else: lim[y, x] = np.median(reg[y, x0:x1][ok], 0)
suave = cv2.GaussianBlur(lim, (0, 0), 2.2)
lim = np.where(mk[..., None], suave, lim)
base = Image.fromarray(np.clip(lim, 0, 255).astype(np.uint8))
fonte = 'C:/Windows/Fonts/Groovy Script.otf'
def faixa_com(txt, arq):
    im = base.copy().convert('RGBA'); d = ImageDraw.Draw(im)
    tam = 52
    while True:
        f = ImageFont.truetype(fonte, tam); bb = d.textbbox((0, 0), txt, font=f)
        if bb[2] - bb[0] <= 370 or tam < 24: break
        tam -= 2
    w, h = bb[2] - bb[0], bb[3] - bb[1]
    x = (im.width - w) / 2 - bb[0]; y = (im.height - h) / 2 - bb[1] - 2
    sombra = Image.new('RGBA', im.size, (0, 0, 0, 0)); ds = ImageDraw.Draw(sombra)
    ds.text((x + 2, y + 3), txt, font=f, fill=(60, 0, 0, 200)); sombra = sombra.filter(ImageFilter.GaussianBlur(2))
    im = Image.alpha_composite(im, sombra); ImageDraw.Draw(im).text((x, y), txt, font=f, fill=(252, 236, 210, 255))
    im.convert('RGB').save(arq, quality=95)
for nome, txt in [('romance', 'Especial Romance'), ('comedia', 'Especial Comédia'), ('terror', 'Especial Terror'), ('2026', 'Lançamentos 2026')]:
    faixa_com(txt, f'../tema/faixas/{nome}.png')
print('ok', (X0, Y0, X1 - X0, Y1 - Y0))
