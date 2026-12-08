# Arte "Cinema em Casa" (1672x941): fundo sem as capas + capas recortadas.
from PIL import Image
import numpy as np
from scipy.ndimage import binary_dilation, gaussian_filter
A = Image.open('arte-v2.png').convert('RGB')
a = np.asarray(A).astype(np.float32); H, W = a.shape[:2]
yy, xx = np.mgrid[0:H, 0:W]
m = (xx >= 126) & (xx <= 1324) & (yy >= 222) & (yy <= 750)          # grade de capas + fitas
board = (xx >= 96) & (xx <= 1342) & (yy >= 205) & (yy <= 785)
w = (board & ~binary_dilation(m, iterations=8)).astype(np.float32)
fill = None
for sig in (160, 60, 25):
    ws = gaussian_filter(w, sig)
    f = np.dstack([gaussian_filter(a[..., c] * w, sig) / np.maximum(ws, 1e-6) for c in range(3)])
    if fill is None: fill = f
    else:
        k = np.clip(ws * 4, 0, 1)[..., None]; fill = fill * (1 - k) + f * k
fill += np.random.default_rng(2).normal(0, 1.0, fill.shape)
alpha = np.where(m, 1.0, gaussian_filter(m.astype(np.float32), 2.5))[..., None]
out = a * (1 - alpha) + fill * alpha
Image.fromarray(np.clip(out, 0, 255).astype(np.uint8)).save('../tema/cinema/fundo.jpg', quality=90)

cols = [(141, 318), (342, 517), (540, 714), (738, 912), (936, 1108), (1134, 1310)]
nomes = ['aquele-natal','operacao-natal','correndo-para-o-natal','diario-de-um-banana-natal','missao-resgate-de-natal',
         'um-sonho-de-ferias','esqueceram-de-mim','grinch-2018','o-grinch-classico','um-dia-daqueles','zootopia-2','meu-papai-e-noel']
caixas = [(x0 + 4, 241, x1 - 4, 449) for x0, x1 in cols] + [(x0 + 4, 513, x1 - 4, 702) for x0, x1 in cols]
for n, c in zip(nomes, caixas):
    A.crop(c).resize(((c[2]-c[0])*2, (c[3]-c[1])*2), Image.LANCZOS).save(f'../capas/{n}.jpg', quality=92)
print('ok')
