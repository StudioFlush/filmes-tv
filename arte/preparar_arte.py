# Separa a arte em: fundo (quadro limpo), capas, logos dos streamings e botao Sortear.
from PIL import Image, ImageFilter
import numpy as np, json, os
A = Image.open('arte-original.webp').convert('RGB')
# tira a seta do mouse da arte (na TV nao tem mouse)
import cv2
_c = np.asarray(A).copy(); x0, y0, x1, y1 = 958, 876, 1016, 950
reg = _c[y0:y1, x0:x1].astype(int)
lum = reg.mean(-1); sat = reg.max(-1) - reg.min(-1)
mk = ((lum > 200) & (sat < 40)) | (lum < 28)
mk = cv2.dilate(mk.astype(np.uint8), np.ones((3, 3), np.uint8), iterations=2)
full = np.zeros(_c.shape[:2], np.uint8); full[y0:y1, x0:x1] = mk
_c = cv2.inpaint(_c, full, 4, cv2.INPAINT_TELEA)
A = Image.fromarray(_c)
a = np.asarray(A).astype(np.float32)
H, W = a.shape[:2]
yy, xx = np.mgrid[0:H, 0:W]

# --- mascara: onde ficam as capas/fitas/logos (sera repintado) ---
nota_x = 1270 - (yy - 580) * 7 / 315          # borda esquerda inclinada da nota
m = np.zeros((H, W), bool)
m |= (xx >= 128) & (xx <= 1434) & (yy >= 196) & (yy <= 503)                 # fileira 1
m |= (xx >= 124) & (yy >= 505) & (yy <= 797) & (((yy < 575) & (xx <= 1300)) | ((yy >= 575) & (xx <= nota_x)))
m |= (xx >= 470) & (xx <= 1090) & (yy >= 798) & (yy <= 928)                 # botao (volta por cima como imagem)

# --- amostras do quadro para ajustar um degrade suave ---
board = (xx >= 104) & (xx <= 1446) & (yy >= 160) & (yy <= 905)
excl = m.copy()
excl |= (xx >= 385) & (xx <= 1170) & (yy <= 205)                            # letreiro
excl |= (xx >= 1250) & (yy >= 500)                                          # nota + pipoca
excl |= (xx >= 215) & (xx <= 535) & (yy >= 860)                             # balde de pipoca
amostra = board & ~excl
# afastar das bordas da mascara (brilho das molduras) e preencher por convolucao normalizada
from scipy.ndimage import binary_dilation, gaussian_filter
w = (amostra & ~binary_dilation(m, iterations=8)).astype(np.float32)
fill = None
for sig in (160, 60, 25):
    ws = gaussian_filter(w, sig)
    f = np.dstack([gaussian_filter(a[..., c] * w, sig) / np.maximum(ws, 1e-6) for c in range(3)])
    if fill is None: fill = f
    else:
        k = np.clip(ws * 4, 0, 1)[..., None]
        fill = fill * (1 - k) + f * k
fill += np.random.default_rng(2).normal(0, 1.0, fill.shape)
soft = gaussian_filter(m.astype(np.float32), 2.5)
alpha = np.where(m, 1.0, soft)[..., None]
out = a * (1 - alpha) + fill * alpha
Image.fromarray(np.clip(out, 0, 255).astype(np.uint8)).save('../tema/natal/fundo.jpg', quality=90)

# --- capas (recorte dentro da moldura, acima da fita) ---
r1 = [(147,327),(366,546),(581,761),(796,975),(1009,1190),(1227,1414)]
r2 = [(143,313),(340,503),(529,693),(718,884),(910,1075),(1102,1266)]
nomes = ['aquele-natal','operacao-natal','correndo-para-o-natal','diario-de-um-banana-natal','missao-resgate-de-natal',
         'um-sonho-de-ferias','esqueceram-de-mim','grinch-2018','o-grinch-classico','um-dia-daqueles','zootopia-2','meu-papai-e-noel']
caixas = [(x0+2, 215, x1-2, 431) for x0, x1 in r1] + [(x0+2, 524, x1-2, 699) for x0, x1 in r2]
for n, c in zip(nomes, caixas):
    A.crop(c).resize(((c[2]-c[0])*2, (c[3]-c[1])*2), Image.LANCZOS).save(f'../capas/{n}.jpg', quality=92)

# --- logos (fundo escuro vira transparente) ---
def logo(caixa, nome):
    p = np.asarray(A.crop(caixa)).astype(np.float32)
    borda = np.concatenate([p[0], p[-1], p[:, 0], p[:, -1]])
    bg = np.median(borda, 0)
    al = np.clip(np.abs(p - bg).max(-1) / 70, 0, 1)
    col = (p - bg * (1 - al[..., None])) / np.maximum(al[..., None], 1e-3)
    rgba = np.dstack([np.clip(col, 0, 255), al * 255]).astype(np.uint8)
    im = Image.fromarray(rgba, 'RGBA'); im = im.resize((im.width*2, im.height*2), Image.LANCZOS)
    im.save(f'../app/src/main/assets/img/logo-{nome}.png')
logo((159, 468, 236, 498), 'netflix')
logo((376, 467, 454, 497), 'prime')
logo((816, 465, 890, 500), 'disney')
logo((734, 762, 813, 791), 'hbomax')

# --- botao Sortear (com o brilho), volta por cima do fundo no mesmo lugar ---
A.crop((470, 798, 1090, 928)).save('../tema/natal/botao-sortear.png')
print('ok')
