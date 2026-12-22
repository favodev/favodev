"""Regenera assets/keynote-dark.svg y assets/keynote-light.svg del README de perfil.

Lee las contribuciones actuales desde la API GraphQL de GitHub y vuelve a dibujar el diseño
(la terminal, y el contador de contribuciones con un gato 3D encima que le bota el último dígito) con esos datos.
Los cuadros del gato ya vienen renderizados en scripts/cat/cat-{dark,light}.json; ver scripts/cat/render_cat.py.

Uso:  GITHUB_TOKEN=... python scripts/build_profile.py <usuario> <carpeta_salida>
En GitHub Actions el token lo entrega el propio workflow.
Solo usa la librería estándar de Python. Las fuentes se incrustan como subset desde Google Fonts (svgkit.py).
"""
import json
import math
import os
import shutil
import sys
import tempfile
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from svgkit import Fonts, esc, fam  # noqa: E402

USER, DEST = sys.argv[1], Path(sys.argv[2])

QUERY = """query($login: String!) {
  user(login: $login) {
    createdAt
    contributionsCollection {
      contributionCalendar {
        totalContributions
        weeks { contributionDays { date contributionCount } }
      }
    }
  }
}"""
_req = urllib.request.Request(
    "https://api.github.com/graphql",
    data=json.dumps({"query": QUERY, "variables": {"login": USER}}).encode(),
    headers={"Authorization": f"bearer {os.environ['GITHUB_TOKEN']}",
             "Content-Type": "application/json", "User-Agent": "profile-readme-builder"},
)
_data = json.load(urllib.request.urlopen(_req, timeout=30))
if _data.get("errors"):
    raise SystemExit(f"GraphQL error: {_data['errors']}")
_user = _data["data"]["user"]
_cal = _user["contributionsCollection"]["contributionCalendar"]

WEEKLY = [sum(d["contributionCount"] for d in w["contributionDays"]) for w in _cal["weeks"]]
TOTAL = _cal["totalContributions"]
MAXW = max(WEEKLY) or 1
TOP3 = ", ".join(str(v) for v in sorted(WEEKLY, reverse=True)[:3])
_created = datetime.fromisoformat(_user["createdAt"].replace("Z", "+00:00")).date()
YEARS = (datetime.now(timezone.utc).date() - _created).days // 365
UPTIME = f"up {YEARS} year{'' if YEARS == 1 else 's'} · load average: "

OUT = Path(tempfile.mkdtemp())


def pct(t, T):
    return round(max(0.0, min(100.0, t / T * 100)), 3)


def write(name, body, w, h, fonts, css, title):
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="{esc(title)}">'
           f'<title>{esc(title)}</title><style>{fonts.css()}{css}'
           '</style>'
           f'{body}</svg>')
    (OUT / name).write_text(svg, encoding="utf-8")
    print(f"{name}: {len(svg)//1024} KB")


CAT = Path(__file__).resolve().parent / "cat"
T = 9.0       # ciclo compartido por la terminal, el gato y el dígito
HIT = 3.56    # momento del manotazo


def mini_terminal(F, css, x, y, w, h, c):
    bg = "#0b0f14"
    C = dict(g="#7ee787", cy="#56d4dd", w="#e6edf3", o="#c9d1d9", d="#6e7681", b="#79c0ff", y="#e3b341", ok="#3fb950")
    fs, cw, lh = 11, 6.6, 14.2
    lx = x + 16
    top, bot = y + 30, y + h - 8
    padt = 7
    V = int((bot - top - padt) // lh)
    out = [f'<rect x="{x+0.5:.1f}" y="{y+0.5:.1f}" width="{w-1:.1f}" height="{h-1:.1f}" rx="16" fill="{bg}" stroke="{c["line"]}"/>']
    out.append("".join(f'<circle cx="{x+18+i*13}" cy="{y+16}" r="4" fill="{col}"/>' for i, col in enumerate(["#ff5f57", "#febc2e", "#28c840"])))
    out.append(f'<text x="{x+w/2:.1f}" y="{y+19.5}" text-anchor="middle" fill="#6e7681" style="{fam("Geist Mono",400)};font-size:10px">{F.t("favodev@github: ~","Geist Mono",400)}</text>')

    kv = lambda k, v: ("row", [(f"{k:<9}", C["b"]), (v, C["o"])])
    script = [("cmd", "whoami"), ("out", [("Fernando Vergara", C["w"])]),
              ("blank", None), ("cmd", "cat profile.yml"),
              kv("degree:", "Ingeniero Civil Informático"), kv("role:", "full-stack & mobile developer"), kv("also:", "devops"),
              ("blank", None), ("cmd", "cat stack.yml"),
              kv("mobile:", "flutter · dart · react native"), kv("web:", "typescript · react · node"),
              kv("backend:", "java · go · python"), kv("systems:", "rust · tauri · c++"),
              kv("infra:", "docker · terraform · ci/cd"), kv("extra:", "ai development · linux"),
              ("blank", None), ("cmd", "uptime"),
              ("out", [(UPTIME, C["o"]), (TOP3, C["y"])]),
              ("err", [("cat: contributions: digit knocked over", "#ff7b72")]), ("prompt", None)]

    # tiempos de aparición
    LEAD, KEY = 0.08, 0.034
    t = 0.25
    times = []
    for kind, val in script:
        if kind == "cmd":
            times.append(t)
            t += LEAD + len(val) * KEY + 0.1
        elif kind == "blank":
            times.append(None)
        elif kind == "row":
            times.append(t)
            t += 0.1
        else:
            if kind == "err":  # el error aparece justo después del manotazo
                t = max(t, HIT + 0.18)
            times.append(t)
            t += 0.16
    for i in range(len(times) - 1, -1, -1):
        if times[i] is None:
            times[i] = times[i + 1]
    assert t < T * 0.8, t

    p = lambda tt: pct(tt, T)
    lines = []
    shift_pts = [(0.0, 0.0)]
    prev = 0.0
    for i, ((kind, val), ti) in enumerate(zip(script, times)):
        by = top + padt + (i + 1) * lh - 4
        sh = max(0, i + 1 - V) * lh
        if sh > prev:
            shift_pts += [(ti, prev), (ti + 0.28, sh)]
            prev = sh
        k = f"m{i}"
        css.append(f"@keyframes {k}{{0%,{max(p(ti)-0.01,0)}%{{opacity:0}}{p(ti)}%,93%{{opacity:1}}96.5%,100%{{opacity:0}}}}")
        anim = f"animation:{k} {T}s infinite"
        st = f'{fam("Geist Mono",400)};font-size:{fs}px;white-space:pre'
        if kind == "blank":
            continue
        if kind in ("cmd", "prompt"):
            pre = (f'<tspan fill="{C["cy"]}">{F.t("~ ","Geist Mono",400)}</tspan>'
                   f'<tspan fill="{C["g"]}">{F.t("$ ","Geist Mono",400)}</tspan>')
            sx = lx + 4 * cw
            if kind == "prompt":
                lines.append(f'<g style="{anim}"><text x="{lx}" y="{by:.1f}" xml:space="preserve" style="{st}">{pre}</text>'
                             f'<rect class="mblink" x="{sx:.1f}" y="{by-10:.1f}" width="{cw:.1f}" height="12" fill="{C["g"]}"/></g>')
                continue
            n = len(val)
            te = ti + LEAD + n * KEY
            css.append(f"@keyframes mt{i}{{0%,{p(ti+LEAD)}%{{transform:translateX(0)}}{p(te)}%,100%{{transform:translateX({n*cw:.1f}px)}}}}"
                       f"@keyframes mc{i}{{0%,{max(p(ti)-0.01,0)}%{{opacity:0}}{p(ti)}%,{p(te+0.1)}%{{opacity:1}}{p(te+0.11)}%,100%{{opacity:0}}}}")
            lines.append(f'<g style="{anim}"><text x="{lx}" y="{by:.1f}" xml:space="preserve" style="{st}">{pre}'
                         f'<tspan fill="{C["w"]}">{F.t(val,"Geist Mono",400)}</tspan></text>'
                         f'<g class="cover" style="animation:mt{i} {T}s infinite;animation-timing-function:steps({n},end)">'
                         f'<rect x="{sx-1:.1f}" y="{by-11:.1f}" width="{n*cw+10:.1f}" height="15" fill="{bg}"/>'
                         f'<rect x="{sx:.1f}" y="{by-10:.1f}" width="{cw:.1f}" height="12" fill="{C["g"]}" style="animation:mc{i} {T}s infinite"/></g></g>')
        else:
            tsp = "".join(f'<tspan fill="{col}">{F.t(txt,"Geist Mono",400)}</tspan>' for txt, col in val)
            lines.append(f'<text x="{lx}" y="{by:.1f}" xml:space="preserve" style="{st};{anim}">{tsp}</text>')

    # desplazamiento suave del contenido a medida que avanza
    fin = prev
    kf = "".join(f"{p(tt)}%{{transform:translateY({-v:.1f}px)}}" for tt, v in shift_pts)
    kf += f"93%{{transform:translateY({-fin:.1f}px)}}97.9%{{transform:translateY({-fin:.1f}px)}}98%,100%{{transform:translateY(0)}}"
    css.append(f"@keyframes mscroll{{{kf}}}.mscroll{{animation:mscroll {T}s ease-in-out infinite}}"
               ".mblink{animation:mbl 1.05s steps(1) infinite}@keyframes mbl{50%{opacity:0}}")
    out.append(f'<clipPath id="mclip"><rect x="{x+2}" y="{top}" width="{w-4}" height="{bot-top}"/></clipPath>'
               f'<g clip-path="url(#mclip)"><g class="mscroll">{"".join(lines)}</g></g>')
    if len(shift_pts) > 1:  # hubo desplazamiento: difumina el borde de arriba
        ft = shift_pts[1][0]
        out.append(f'<defs><linearGradient id="mfade" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{bg}"/>'
                   f'<stop offset="1" stop-color="{bg}" stop-opacity="0"/></linearGradient></defs>'
                   f'<rect class="mfadeR" x="{x+2}" y="{top}" width="{w-4}" height="12" fill="url(#mfade)"/>')
        css.append(f"@keyframes mfd{{0%,{p(ft)}%{{opacity:0}}{p(ft+0.28)}%,97.9%{{opacity:1}}98%,100%{{opacity:0}}}}.mfadeR{{animation:mfd {T}s infinite}}")
    return "".join(out)


def fall(x_max, floor):
    """Trayectoria del dígito: dos toques de la pata, el golpe, gravedad y rebotes. Devuelve (t, dx, dy, giro, escala)."""
    pts = [(2.80, 0, 0, 0, 1), (2.84, 3, 0, 5, 1), (2.94, 0, 0, -2, 1), (3.03, 4, 0, 8, 1), (3.16, 0, 0, 0, 1), (HIT - 0.01, 0, 0, 0, 1)]
    t, x, y, r, vx, vy, w, dt = HIT, 6.0, 0.0, 12.0, 265.0, -190.0, 420.0, 1 / 60
    while x < x_max:
        pts.append((t, x, y, r, 1 + 0.22 * min(1, (t - HIT) / 0.3)))
        t, vy = t + dt, vy + 1500 * dt
        x, y, r = x + vx * dt, y + vy * dt, r + w * dt
        if y > floor and vy > 0:
            y, vy, vx, w = floor, -0.55 * vy, 0.9 * vx, 0.75 * w
    return pts, t


def cat_layer(css, theme, cx, top):
    """El gato: cada cuadro es una imagen que se enciende en su momento del ciclo. cx = centro de la cabeza, top = borde de la tarjeta."""
    d = json.loads((CAT / f"cat-{theme}.json").read_text())
    assert d["loop"] == T
    (w, h), (ox, oy) = d["size"], d["origin"]
    q = lambda t: f"{t / T * 100:.3f}%"
    out = []
    for i, (t0, dur, img) in enumerate(d["frames"]):
        t1 = t0 + dur
        kf = f"{q(t0)}{{visibility:visible}}"
        if t1 > T + 1e-6:
            kf = f"0%{{visibility:visible}}{q(t1 - T)}{{visibility:hidden}}" + kf
        else:
            kf = ("" if t0 < 1e-6 else "0%{visibility:hidden}") + kf + f"{q(t1)}{{visibility:hidden}}"
        css.append(f"@keyframes c{i}{{{kf}}}")
        out.append(f'<image href="data:image/webp;base64,{img}" x="{cx+ox:.1f}" y="{top+1+oy:.1f}" width="{w}" height="{h}" '
                   f'{"class=" + chr(34) + "c0" + chr(34) + " " if i == 0 else ""}style="visibility:hidden;animation:c{i} {T}s step-end infinite"/>')
    return "<g>" + "".join(out) + "</g>"


def build_keynote(theme):
    F = Fonts()
    dark = theme == "dark"
    c = dict(tile="#11161d" if dark else "#f6f8fa", line="#262d36" if dark else "#d8dee4",
             ink="#e6edf3" if dark else "#1f2328", mut="#8b949e" if dark else "#59636e", acc="#f5c542" if dark else "#b07d00")
    W, H, g = 840, 330, 12
    CW, R = (W - g) // 2, 210  # ancho de cada tarjeta; alto de la de contribuciones (el gato ocupa el resto)
    parts, css = [], []
    q = lambda t: f"{t / T * 100:.3f}%"

    # --- terminal (izquierda, a todo el alto)
    parts.append(mini_terminal(F, css, 0, 0, CW, H, c))

    # --- contribuciones (derecha, abajo): contador y la línea semanal a todo el ancho
    x, y, w, h = CW + g, H - R, CW, R
    parts.append(f'<rect x="{x+0.5:.1f}" y="{y+0.5:.1f}" width="{w-1:.1f}" height="{h-1:.1f}" rx="16" fill="{c["tile"]}" stroke="{c["line"]}"/>')
    parts.append(f'<clipPath id="odo"><rect x="{x+20}" y="{y+22}" width="190" height="46"/></clipPath><g clip-path="url(#odo)">')
    big = f'{fam("Geist",600)};font-size:44px'
    dx, di, digits = x + 22, 0, f"{TOTAL:,}"
    for n, ch in enumerate(digits):
        if ch == ",":
            parts.append(f'<text x="{dx}" y="{y+60}" fill="{c["ink"]}" style="{big}">{F.t(",","Geist",600)}</text>')
            dx += 12
            continue
        d = int(ch)
        col = "".join(f'<text x="{dx+13}" text-anchor="middle" y="{y+60+k*50}" fill="{c["ink"]}" style="{big}">{F.t(str(k % 10),"Geist",600)}</text>' for k in range(11 + d))
        roll = f'<g style="transform:translateY({-(10+d)*50}px);animation:r{di} 1.3s cubic-bezier(.2,.8,.2,1) {0.15+0.12*di:.2f}s backwards">{col}</g>'
        css.append(f"@keyframes r{di}{{from{{transform:translateY(0)}}}}")
        if n == len(digits) - 1:
            lx, last = dx + 13, ch
            roll = f'<g class="keep">{roll}</g>'
        parts.append(roll)
        dx += 26
        di += 1
    parts.append('</g>')
    parts.append(f'<text x="{x+22}" y="{y+90}" fill="{c["mut"]}" style="{fam("Geist",400)};font-size:13.5px">{F.t("contributions / 12 months","Geist",400)}</text>')
    sx0, sx1, sy0, sy1 = x + 22, x + w - 22, y + 112, y + h - 30
    pts = [(sx0 + i * (sx1 - sx0) / (len(WEEKLY) - 1), sy1 - v / MAXW * (sy1 - sy0)) for i, v in enumerate(WEEKLY)]
    dpath = "M" + " L".join(f"{px:.1f} {py:.1f}" for px, py in pts)
    L = sum(math.dist(pts[i], pts[i + 1]) for i in range(len(pts) - 1))
    parts.append(f'<path d="{dpath} L{sx1:.1f} {sy1} L{sx0:.1f} {sy1}Z" fill="{c["acc"]}" class="area" opacity=".12"/>'
                 f'<path d="{dpath}" fill="none" stroke="{c["acc"]}" stroke-width="1.8" stroke-linejoin="round" class="spark" style="stroke-dasharray:{L:.0f}"/>')
    css.append(f"@keyframes draw{{from{{stroke-dashoffset:{L:.0f}}}}}")
    ex, ey = pts[-1]
    parts.append(f'<circle cx="{ex:.1f}" cy="{ey:.1f}" r="3.2" fill="{c["acc"]}" class="endp"/>'
                 f'<text x="{sx0}" y="{y+h-10}" fill="{c["mut"]}" style="{fam("Geist Mono",400)};font-size:10px">{F.t(f"{len(WEEKLY)} weeks","Geist Mono",400)}</text>'
                 f'<text x="{sx1}" y="{y+h-10}" text-anchor="end" fill="{c["mut"]}" style="{fam("Geist Mono",400)};font-size:10px">{F.t(f"peak {MAXW}/wk","Geist Mono",400)}</text>')

    # --- el dígito que cae: detrás de la pata hasta el golpe, delante de todo después
    path, end = fall(x + w - lx + 20, H - (y + 44) - 15)
    kf, prev = f"0%,{q(2.79)}{{transform:translate(0,0);visibility:hidden}}", -1
    for t, a, b, r, s in path:
        if t - prev >= 0.03:
            kf += f"{q(t)}{{visibility:visible;transform:translate({a:.1f}px,{b:.1f}px) rotate({r:.0f}deg) scale({s:.2f})}}"
            prev = t
    kf += f"{q(end)},100%{{visibility:hidden}}"
    back = end + 0.35  # el dígito nuevo entra rodando
    css.append(f"@keyframes fall{{{kf}}}.fall{{visibility:hidden;animation:fall {T}s linear infinite;transform-box:view-box;transform-origin:{lx}px {y+44}px}}"
               f"@keyframes pre{{{q(HIT+.05)},100%{{opacity:0}}}}.pre{{animation:pre {T}s step-end infinite}}"
               f"@keyframes post{{0%{{opacity:0}}{q(HIT+.05)},100%{{opacity:1}}}}.post{{opacity:0;animation:post {T}s step-end infinite}}"
               f"@keyframes keep{{0%,{q(2.79)}{{transform:translateY(0);opacity:1}}{q(2.795)},{q(back)}{{transform:translateY(-52px);opacity:0}}"
               f"{q(back+.01)}{{transform:translateY(-52px);opacity:1}}{q(back+.5)}{{transform:translateY(3px)}}{q(back+.65)},100%{{transform:translateY(0)}}}}"
               f".keep{{animation:keep {T}s ease-out infinite}}")
    dig = (f'<text class="fall" x="{lx}" text-anchor="middle" y="{y+60}" fill="{c["ink"]}" stroke="{c["tile"]}" stroke-width="3" '
           f'style="{big};paint-order:stroke">{F.t(last,"Geist",600)}</text>')
    hx = lx + 25  # centro de la cabeza
    parts.append(f'<g class="pre">{dig}</g>' + cat_layer(css, theme, hx, y) + f'<g class="post">{dig}</g>')

    # --- zzz mientras duerme, como en el avatar
    zz = "#c9d1d9" if dark else "#59636e"
    for i, (ox, sz) in enumerate([(12, 9), (20, 13), (30, 17)]):
        css.append(f"@keyframes z{i}{{0%{{opacity:0;transform:translate(0,8px)}}30%{{opacity:.85}}75%,100%{{opacity:0;transform:translate(7px,-{10+i*3}px)}}}}")
        parts.append(f'<g class="zz"><text x="{hx+ox}" y="{y-84-i*9}" fill="{zz}" style="{fam("Geist",400)};font-size:{sz}px;opacity:0;animation:z{i} 3s ease-out {i*.4:.1f}s infinite both">{F.t("z","Geist",400)}</text></g>')
    css.append(f"@keyframes zz{{0%,{q(.85)}{{opacity:1}}{q(1.0)},{q(6.6)}{{opacity:0}}{q(6.9)},100%{{opacity:1}}}}.zz{{animation:zz {T}s linear infinite}}")

    css.append(".spark{animation:draw 1.8s ease-out .3s backwards}"
               ".area{animation:af 1s ease 1.8s backwards}@keyframes af{from{opacity:0}}"
               ".endp{animation:ep 2s ease-in-out 2.2s infinite;transform-box:fill-box;transform-origin:center}@keyframes ep{0%,100%{transform:scale(1)}50%{transform:scale(1.8);opacity:.5}}"
               # sin movimiento: gato dormido, número completo y la terminal ya escrita
               "@media(prefers-reduced-motion:reduce){*{animation:none!important}.c0{visibility:visible!important}.cover,.mfadeR{display:none}}")
    write(f"keynote-{theme}.svg", "".join(parts), W, H, F, "".join(css),
          "Fernando Vergara: terminal, and contributions in the last 12 months with a cat that knocks the last digit over")


if __name__ == "__main__":
    # se construyen ambas versiones en una carpeta temporal y solo al final se reemplazan
    build_keynote("dark")
    build_keynote("light")
    DEST.mkdir(parents=True, exist_ok=True)
    for theme in ("dark", "light"):
        shutil.move(str(OUT / f"keynote-{theme}.svg"), str(DEST / f"keynote-{theme}.svg"))
    print(f"total={TOTAL} peak={MAXW} top3={TOP3} years={YEARS} weeks={len(WEEKLY)}")
