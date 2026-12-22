"""Renderiza los cuadros del gato (una sola vez) y los guarda en base64 para que build_profile.py los incruste.

Uso: python render_cat.py <carpeta salida> [hoja.png]      Necesita GPU, moderngl, numpy y pillow.
"""
import base64, io, json, math, sys, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import numpy as np
from PIL import Image
from glkit import Shader, u8

HERE = Path(__file__).resolve().parent
T, A0, A1 = 9.0, 0.9, 6.7          # ciclo; entre A0 y A1 está despierto
U = 46                              # px del SVG por unidad 3D
VX, VY, VW, VH = -1.95, -2.35, 7.0, 4.6
PX, PY = round(VW * U), round(VH * U)
SCALE = 1.7                         # px de imagen por px del SVG
SW, SH = round(PX * SCALE), round(PY * SCALE)
REST = (-.72, -.27, 1.10)


def sm(a):
    a = min(max(a, 0.), 1.)
    return a * a * (3 - 2 * a)


def tr(t, *keys):
    if t <= keys[0][0]:
        return keys[0][1]
    for (t0, v0), (t1, v1) in zip(keys, keys[1:]):
        if t < t1:
            k = sm((t - t0) / (t1 - t0))
            return tuple(a + (b - a) * k for a, b in zip(v0, v1)) if isinstance(v0, tuple) else v0 + (v1 - v0) * k
    return keys[-1][1]


def pose(t):
    t %= T
    if not A0 <= t < A1:
        w = 2 * math.pi * ((t - A1) % T) / (T - A1 + A0)
        return dict(eyeO=0., squint=0., breath=math.sin(w), earL=0., earB=0., headY=0., headP=0., headR=0., lift=0., dil=.2,
                    tailT=w, tailA=.12, handOn=0., look=(0., 0.), hand=REST)
    D = A1 - A0
    awake = tr(t, (1.0, 0.), (1.6, 1.), (5.9, 1.), (6.6, 0.))
    return dict(
        breath=math.sin(4 * math.pi * (t - A0) / D) * (1 - .35 * awake),
        tailT=8 * math.pi * (t - A0) / D, tailA=.12 + awake * tr(t, (1.5, .16), (2.4, .30), (3.4, .34), (3.6, .16), (4.4, .24), (6., .12)),
        earL=tr(t, (.90, 0.), (.98, 1.), (1.07, 0.), (1.15, 1.), (1.27, 0.), (4.62, 0.), (4.7, .7), (4.82, 0.)),
        earB=tr(t, (3.42, 0.), (3.56, .8), (3.85, .5), (4.2, 0.)),
        eyeO=tr(t, (1.05, 0.), (1.2, .34), (1.29, .24), (1.43, 1.), (4.96, 1.), (5.05, 0.), (5.11, 0.), (5.26, .60), (5.85, .56), (6.25, 0.)),
        squint=tr(t, (5.05, 0.), (5.11, .9), (5.85, .9), (6.2, 0.)),
        lift=tr(t, (1.15, 0.), (1.5, .15), (3.5, .13), (3.62, .08), (4.0, .19), (5.8, .15), (6.5, 0.)),
        headY=tr(t, (1.45, 0.), (1.65, .20), (1.85, .20), (2.05, .06), (3.55, .06), (3.95, -.22), (4.5, -.26), (4.75, 0.)),
        headR=tr(t, (1.5, 0.), (2.2, .13), (3.18, .11), (3.29, -.02), (3.46, -.02), (3.6, .05), (4.0, -.07), (4.55, -.04), (4.85, .10), (5.8, .10), (6.5, 0.)),
        headP=tr(t, (1.4, 0.), (2.05, .15), (3.18, .16), (3.29, 0.), (3.46, 0.), (3.58, .18), (4.1, .28), (4.5, .24), (4.75, 0.)),
        look=tr(t, (1.46, (0., 0.)), (1.56, (-1., -.1)), (1.84, (-1., -.1)), (1.95, (-.35, -1.)), (3.19, (-.35, -1.)), (3.26, (0., .05)), (3.47, (0., .05)),
                (3.53, (-.35, -1.)), (3.70, (.2, -1.)), (4.05, (.8, -.95)), (4.5, (1., -.7)), (4.66, (0., 0.))),
        dil=tr(t, (1.4, .16), (1.9, .22), (2.4, .95), (3.19, .95), (3.3, .55), (3.5, .95), (4.1, .9), (4.8, .5), (6., .4)),
        handOn=sm((t - 2.15) / .2) * (1 - sm((t - 4.15) / .25)),
        hand=tr(t, (2.15, REST), (2.40, (-1.0, -.66, 1.52)), (2.60, (-1.06, -.82, 1.5)), (2.75, (-1.15, -1.2, 1.42)), (2.83, (-1.01, -1.23, 1.42)),
                (2.93, (-1.17, -1.19, 1.44)), (3.03, (-.99, -1.23, 1.42)), (3.15, (-1.19, -1.15, 1.48)), (3.5, (-1.27, -1.08, 1.5)),
                (3.62, (-.30, -1.26, 1.46)), (3.74, (.08, -1.0, 1.5)), (4.05, (-.35, -.6, 1.45)), (4.4, REST)))


def times():
    """(inicio, duración): lento al dormir, 25 cuadros por segundo en el manotazo."""
    n = 26
    ts = [(A1 + i * (T - A1 + A0) / n, (T - A1 + A0) / n) for i in range(n)]
    for a, b, k in ((A0, 2.6, 26), (2.6, 4.1, 38), (4.1, A1, 39)):
        ts += [(a + i * (b - a) / k, (b - a) / k) for i in range(k)]
    return ts


if __name__ == '__main__':
    out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
    s = Shader((HERE / 'cat.glsl').read_text(encoding='utf-8'), SW, SH, ss=2, strips=6, outs=2)
    t0, ts, fr = time.time(), times(), {'dark': [], 'light': []}
    worst = 0.
    for a, d in ts:
        k = 5 if 3.45 < a < 3.85 else 2
        o = m = 0
        for j in range(k):  # obturador abierto medio cuadro: da el barrido del manotazo
            p, q = s.render(VIEW=(VX, VY, VW, 9.), shadowK=.55, **pose(a + d * (.25 + .5 * (j + .5) / k)))
            assert np.isfinite(p).all() and np.isfinite(q).all(), a
            o, m = o + p / k, m + q / k
        edge = max(o[0, :, 3].max(), o[-1, :, 3].max(), o[:, 0, 3].max(), o[:, -1, 3].max()); worst = max(worst, float(edge))
        A = m[..., 3:]; sh = np.clip((o[..., 3:] - A) / np.maximum(1 - A, 1e-3), 0, 1)
        for th, rim, sk in (('dark', 1., .72), ('light', .30, .42)):
            al = A + (1 - A) * sh * sk; c = np.clip(o[..., :3] + rim * m[..., :3], 0, 1)
            fr[th].append(Image.fromarray(u8(np.concatenate([np.where(al > 0, c / np.maximum(al, 1e-3), 0), al], -1)), 'RGBA'))
    print('alfa máximo en los bordes (debe ser ~0):', round(worst, 3))
    print('render', round(time.time() - t0, 1), 's', len(ts), 'cuadros')

    def enc(im):
        b = io.BytesIO(); im.save(b, 'WEBP', quality=68, alpha_quality=75, method=6); return base64.b64encode(b.getvalue()).decode()
    with ThreadPoolExecutor(8) as ex:
        for th, ims in fr.items():
            b = list(ex.map(enc, ims))
            (out / f'cat-{th}.json').write_text(json.dumps({'loop': T, 'size': [PX, PY], 'origin': [VX * U, -(VY + VH + .36) * U],
                                                          'frames': [[round(a % T, 4), round(d, 4), x] for (a, d), x in zip(ts, b)]}, separators=(',', ':')))
            print(th, sum(map(len, b)) // 1024, 'KB')
    if len(sys.argv) > 2:
        want = (.0, .98, 1.22, 1.5, 1.7, 2.3, 2.6, 2.83, 3.04, 3.35, 3.52, 3.58, 3.64, 3.8, 4.2, 4.8, 5.04, 5.4, 6.1, 6.5)
        W, H = SW * 3 // 4, SH * 3 // 4; S = Image.new('RGB', (W * 4, H * 5), (17, 22, 29))
        for k, w in enumerate(want):
            i = min(range(len(ts)), key=lambda i: abs((ts[i][0] % T) - w)); im = fr['dark'][i].resize((W, H), Image.LANCZOS); S.paste(im, ((k % 4) * W, (k // 4) * H), im)
        S.save(sys.argv[2])
